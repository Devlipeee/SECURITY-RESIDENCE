"""Integração de perfis, propriedade, uma foto e migração (sem medir acurácia)."""
import base64
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
import cv2
import numpy as np
from werkzeug.security import generate_password_hash
from app import create_app
from database import get_db
from access import authorize
from recognition import FaceEngine,FaceInputError,FaceSetupError,MODEL_ID,identify
ROOT=Path(__file__).resolve().parents[1]

class SystemTest(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.app=create_app({'TESTING':True,'DATABASE':str(Path(self.temp.name)/'test.sqlite3')});self.client=self.app.test_client()
  with self.app.app_context():
   db=get_db();hashed=generate_password_hash('TestPassword123!')
   for pid,name,kind,unit in [(1,'Admin','administrador',None),(2,'Morador A','morador',1),(3,'Morador B','morador',2)]:
    db.execute('INSERT INTO people(id,name,identifier,kind,unit_id,email,password_hash) VALUES (?,?,?,?,?,?,?)',(pid,name,f'ID-{pid}',kind,unit,f'u{pid}@test.local',hashed))
   db.execute("INSERT INTO people(id,name,identifier,kind,unit_id,owner_id) VALUES (4,'Visita A','VIS-4','visitante',1,2),(5,'Visita B','VIS-5','visitante',2,3)")
   db.execute("INSERT INTO permissions(person_id,area_id,starts_at,ends_at,created_by) VALUES (4,1,'2020-01-01T00:00:00Z','2099-01-01T00:00:00Z',2)");db.commit()
 def tearDown(self): self.temp.cleanup()
 def post(self,url,data=None,json=None):
  self.client.get('/login')
  with self.client.session_transaction() as s: token=s['csrf']
  return self.client.post(url,json=json,headers={'X-CSRF-Token':token}) if json is not None else self.client.post(url,data={**(data or {}),'csrf':token})
 def login(self,uid=1): return self.post('/login',{'email':f'u{uid}@test.local','password':'TestPassword123!'})
 def row(self,sql,params=()):
  with self.app.app_context(): return get_db().execute(sql,params).fetchone()
 def change(self,sql,params=()):
  with self.app.app_context():
   db=get_db();db.execute(sql,params);db.commit()
 def fake_photo(self): return b'png',np.eye(1,128,0,dtype='<f4').tobytes()
 def test_01_admin_pages(self):
  self.login()
  for url in ['/dashboard','/people','/people/new','/people/2/edit','/people/4/edit','/account','/settings','/permissions','/permissions?person_id=4','/requests','/history','/camera','/camera?person_id=4','/packages','/finances']:
   with self.subTest(url=url): self.assertEqual(self.client.get(url).status_code,200)
 def test_02_public_registration_pending_no_role_escalation(self):
  data={'nome':'Nova','email':'nova@test.local','unidade':'1','password':'NewPassword123!','confirmation':'NewPassword123!','notice':'1','kind':'administrador','active':'1','owner_id':'1'}
  self.assertEqual(self.post('/register',data).status_code,302)
  p=self.row("SELECT * FROM people WHERE email='nova@test.local'");self.assertEqual(p['kind'],'morador');self.assertEqual(p['approval'],'pendente');self.assertEqual(p['active'],0);self.assertIsNone(p['owner_id'])
  self.assertEqual(self.post('/login',{'email':data['email'],'password':data['password']}).status_code,403)
  self.login();self.post(f"/requests/{p['id']}/review",{'action':'approve','unidade':'1'});self.post('/logout')
  self.assertEqual(self.post('/login',{'email':data['email'],'password':data['password']}).status_code,302)
 def test_03_signup_validation(self):
  form={'nome':'Nova','email':'u2@test.local','unidade':'1','password':'NewPassword123!','confirmation':'NewPassword123!','notice':'1'}
  for changes in [{},{'email':'new@test.local','unidade':'Casa livre'},{'email':'new@test.local','confirmation':'errada'},{'email':'new@test.local','notice':'0'}]:
   self.assertEqual(self.post('/register',{**form,**changes}).status_code,400)
  self.assertEqual(self.row('SELECT COUNT(*) FROM people')[0],5)
 def test_04_admin_only_pages(self):
  self.login(2)
  for url in ['/history','/history.csv','/requests','/settings','/diagnostic','/camera']: self.assertEqual(self.client.get(url).status_code,403,url)
  self.assertEqual(self.post('/requests/3/review',{'action':'approve'}).status_code,403)
  self.assertEqual(self.post('/api/access',json={'area_id':1}).status_code,403)
  html=self.client.get('/dashboard').data.decode();self.assertNotIn('Histórico',html);self.assertNotIn('Solicitações',html)
 def test_05_other_home_idor(self):
  self.login(2)
  for url in ['/people/5/edit','/camera?person_id=5','/people/5/photo','/permissions?person_id=5']: self.assertEqual(self.client.get(url).status_code,403,url)
  for url in ['/people/5/toggle','/people/5/faces/delete','/permissions/5/revoke','/people/5/edit']: self.assertEqual(self.post(url).status_code,403,url)
  self.assertEqual(self.post('/api/faces/5',json={'frame':'x','acknowledged':True}).status_code,403)
  self.assertEqual(self.post('/permissions',{'person_id':'5'}).status_code,403)
  self.assertNotIn(b'Visita B',self.client.get('/people').data)
 def test_06_child_house_and_owner_fixed_server_side(self):
  self.login(2);self.assertEqual(self.post('/people/new',{'nome':'Filho','perfil':'morador','owner_id':'3','unidade':'2'}).status_code,302)
  p=self.row("SELECT * FROM people WHERE name='Filho'");self.assertEqual(p['owner_id'],2);self.assertEqual(p['unit_id'],1);self.assertIsNone(p['password_hash'])
 def test_07_reject_admin_child_profile(self):
  self.login(2);self.post('/people/new',{'nome':'Invasor','perfil':'administrador'});self.assertIsNone(self.row("SELECT * FROM people WHERE name='Invasor'"))
 def test_08_edit_deactivate(self):
  self.login(2);self.post('/people/4/edit',{'nome':'Corrigida','perfil':'visitante','telefone':'999'});self.assertEqual(self.row('SELECT name FROM people WHERE id=4')[0],'Corrigida')
  self.post('/people/4/toggle');self.assertEqual(self.row('SELECT active FROM people WHERE id=4')[0],0)
 def test_09_permission_and_timezone_boundaries(self):
  self.login(2);self.post('/permissions',{'person_id':'4','areas':['1','3'],'inicio':'2026-10-09T10:00','fim':'2026-10-09T12:00'})
  self.assertEqual(self.row('SELECT starts_at FROM permissions WHERE person_id=4 AND area_id=1')[0],'2026-10-09T13:00:00Z')
  with self.app.app_context():
   db=get_db();self.assertTrue(authorize(db,4,1,'2026-10-09T14:00:00Z')[0]);self.assertFalse(authorize(db,4,1,'2026-10-09T15:00:00Z')[0]);self.assertFalse(authorize(db,4,1,'2026-10-09T12:59:59Z')[0])
 def test_10_reject_disallowed_area_and_preserve_previous(self):
  self.login(2);self.post('/permissions',{'person_id':'4','areas':['2'],'inicio':'2026-10-09T10:00','fim':'2026-10-10T12:00'})
  self.assertIsNone(self.row('SELECT * FROM permissions WHERE person_id=4 AND area_id=2'));self.assertIsNotNone(self.row('SELECT * FROM permissions WHERE person_id=4 AND area_id=1'))
 def test_11_revoke(self):
  self.login(2);self.post('/permissions/4/revoke');self.assertIsNone(self.row('SELECT * FROM permissions WHERE person_id=4'))
 def test_12_owner_area_inactive(self):
  with self.app.app_context(): self.assertTrue(authorize(get_db(),4,1)[0])
  self.change('UPDATE people SET active=0 WHERE id=2')
  with self.app.app_context(): self.assertFalse(authorize(get_db(),4,1)[0])
  self.change('UPDATE people SET active=1 WHERE id=2');self.change('UPDATE areas SET active=0 WHERE id=1')
  with self.app.app_context(): self.assertFalse(authorize(get_db(),4,1)[0])
 def test_13_primary_resident_and_pending(self):
  with self.app.app_context(): self.assertTrue(authorize(get_db(),2,2)[0])
  self.change("UPDATE people SET approval='pendente' WHERE id=2")
  with self.app.app_context(): self.assertFalse(authorize(get_db(),2,2)[0])
 def test_14_policy_change(self):
  self.login();self.post('/settings',{'area_id':'1','active':'1','perfis':['morador']})
  with self.app.app_context(): self.assertFalse(authorize(get_db(),4,1)[0])
 def test_15_profile_edit_does_not_change_house_role(self):
  self.login(2);self.post('/account',{'action':'profile','nome':'Novo nome','email':'updated@test.local','telefone':'777','current':'TestPassword123!','unidade':'2','kind':'administrador'})
  p=self.row('SELECT * FROM people WHERE id=2');self.assertEqual(p['name'],'Novo nome');self.assertEqual(p['phone'],'777');self.assertEqual(p['unit_id'],1);self.assertEqual(p['kind'],'morador');self.assertEqual(self.client.get('/dashboard').status_code,302)
 def test_16_current_password_required(self):
  self.login(2);self.post('/account',{'nome':'Errado','email':'wrong@test.local','current':'wrong'});self.assertEqual(self.row('SELECT name FROM people WHERE id=2')[0],'Morador A')
 def test_17_change_password(self):
  self.login(2);self.post('/account',{'action':'password','current':'TestPassword123!','password':'ChangedPassword!','confirmation':'ChangedPassword!'})
  self.assertEqual(self.client.get('/dashboard').status_code,302);self.assertEqual(self.post('/login',{'email':'u2@test.local','password':'ChangedPassword!'}).status_code,302)
 def test_18_csrf_anonymous_throttling(self):
  self.assertEqual(self.client.post('/register').status_code,400);self.assertEqual(self.post('/api/access',json={}).status_code,401)
  for _ in range(8): self.post('/login',{'email':'u2@test.local','password':'wrong'})
  self.assertEqual(self.login(2).status_code,429)
 def test_19_single_photo_duplicate_atomic_replace_delete(self):
  self.login(2);engine=self.app.extensions['face_engine']
  with patch.object(engine,'prepare',return_value=self.fake_photo()):
   for frame in ['one','replacement']: self.assertEqual(self.post('/api/faces/4',json={'frame':frame,'acknowledged':True}).status_code,200)
   self.assertEqual(self.post('/api/faces/2',json={'frame':'duplicate','acknowledged':True}).status_code,422)
  self.assertEqual(self.row('SELECT COUNT(*) FROM face_profiles')[0],1)
  with patch.object(engine,'prepare',side_effect=FaceInputError('Foto inválida')): self.assertEqual(self.post('/api/faces/4',json={'frame':'bad','acknowledged':True}).status_code,422)
  self.assertEqual(self.row('SELECT COUNT(*) FROM face_profiles')[0],1)
  self.post('/people/4/faces/delete');self.assertEqual(self.row('SELECT COUNT(*) FROM face_profiles')[0],0)
 def test_20_notice_required(self):
  self.login(2);self.assertEqual(self.post('/api/faces/4',json={'frame':'one'}).status_code,400)
 def test_21_identification_to_permission_log(self):
  self.login();_,embedding=self.fake_photo();self.change('INSERT INTO face_profiles VALUES (?,?,?,?,?,?,1)',(4,b'png',embedding,MODEL_ID,'2026-10-09T00:00:00Z',2))
  with patch.object(self.app.extensions['face_engine'],'prepare',return_value=self.fake_photo()):
   yes=self.post('/api/access',json={'area_id':1,'frame':'sample'}).json;no=self.post('/api/access',json={'area_id':2,'frame':'sample'}).json
  self.assertTrue(yes['allowed']);self.assertFalse(no['allowed']);self.assertEqual(yes['person'],'Visita A');self.assertEqual(self.row('SELECT COUNT(*) FROM access_events')[0],2)
 def test_22_processing_failure_logs_denial(self):
  self.login()
  with self.assertLogs(self.app.logger,level='ERROR'),patch.object(self.app.extensions['face_engine'],'prepare',side_effect=RuntimeError('simulated')): result=self.post('/api/access',json={'area_id':1,'frame':'x'})
  self.assertFalse(result.json['allowed']);self.assertIn('Falha técnica',result.json['reason']);self.assertEqual(self.row('SELECT allowed FROM access_events')[0],0)
 def test_23_invalid_image_and_area(self):
  self.login();self.assertFalse(self.post('/api/access',json={'area_id':1,'frame':'bad'}).json['allowed']);self.assertEqual(self.post('/api/access',json={'area_id':999,'frame':'bad'}).status_code,400)
 def test_24_catalog_no_free_text(self):
  self.assertEqual(self.row('SELECT COUNT(*) FROM units WHERE listed=1')[0],50);self.login();self.post('/settings',{'target':'area','nome':'test'});self.assertEqual(self.row('SELECT COUNT(*) FROM areas')[0],3)
 def test_25_html_escape(self):
  self.login(2);self.post('/people/new',{'nome':'<script>bad</script>','perfil':'visitante'});text=self.client.get('/people').data;self.assertIn(b'&lt;script&gt;',text);self.assertNotIn(b'<script>bad',text)
 def test_26_finance_is_admin_only_and_records_exact_cents(self):
  self.login(2);self.assertEqual(self.client.get('/finances').status_code,403)
  self.post('/logout');self.login()
  result=self.post('/finances',{'action':'expense','date':'2026-10-15','category':'Energia','description':'Conta de luz','supplier':'Fornecedor','amount':'1.234,56'})
  self.assertEqual(result.status_code,302)
  self.assertEqual(self.row("SELECT amount_cents FROM expenses WHERE category='Energia'")[0],123456)
  self.post('/finances',{'action':'budget','month':'2026-10','category':'Energia','amount':'1500,00'})
  self.assertEqual(self.row("SELECT amount_cents FROM budgets WHERE month='2026-10' AND category='Energia'")[0],150000)
  self.assertEqual(self.post('/finances',{'action':'expense','date':'2026-10-15','category':'Energia','description':'Valor inválido','amount':'-1,00'}).status_code,200)
  self.assertIsNone(self.row("SELECT id FROM expenses WHERE description='Valor inválido'"))
 def test_27_csv_import_deduplicates_and_rolls_back_invalid_rows(self):
  from io import BytesIO
  from werkzeug.datastructures import FileStorage
  self.login()
  payload=b'Data;Categoria;Descri\xc3\xa7\xc3\xa3o;Fornecedor;Valor\n15/10/2026;Limpeza;Servico mensal;Empresa X;250,00\n'
  for _ in range(2):
   self.client.get('/login')
   with self.client.session_transaction() as session: token=session['csrf']
   response=self.client.post('/finances',data={
    'csrf':token,'action':'import','month':'2026-10',
    'file':(BytesIO(payload),'despesas.csv')
   },content_type='multipart/form-data')
   self.assertEqual(response.status_code,302)
  self.assertEqual(self.row("SELECT COUNT(*) FROM expenses WHERE source='csv'")[0],1)
  bad=b'Data;Categoria;Descri\xc3\xa7\xc3\xa3o;Valor\n32/10/2026;Teste;Linha ruim;10,00\n'
  self.client.get('/login')
  with self.client.session_transaction() as session: token=session['csrf']
  self.client.post('/finances',data={
   'csrf':token,'action':'import','month':'2026-10',
   'file':(BytesIO(bad),'invalid.csv')
  },content_type='multipart/form-data')
  self.assertEqual(self.row("SELECT COUNT(*) FROM expenses WHERE source='csv'")[0],1)
 def test_28_packages_are_scoped_and_delivery_is_admin_controlled(self):
  self.login()
  self.assertEqual(self.post('/packages',{'unit_id':'1','carrier':'Correios','package_type':'Caixa','note':'Teste'}).status_code,302)
  package=self.row('SELECT * FROM packages')
  self.assertIsNotNone(package)
  self.post('/logout');self.login(3)
  self.assertNotIn(b'Correios',self.client.get('/packages').data)
  self.assertEqual(self.post(f"/packages/{package['id']}/deliver",{'resident_id':'3'}).status_code,403)
  self.assertEqual(self.post('/packages',{'unit_id':'2'}).status_code,403)
  self.post('/logout');self.login(2)
  self.assertIn(b'Correios',self.client.get('/packages').data)
  self.post('/logout');self.login()
  self.assertEqual(self.post(f"/packages/{package['id']}/deliver",{'resident_id':'2'}).status_code,302)
  self.assertEqual(self.row('SELECT status FROM packages WHERE id=?',(package['id'],))[0],'entregue')

class MigrationTest(unittest.TestCase):
 def test_legacy_preserves_data_maps_unit_keeps_unknown_area_hidden(self):
  with tempfile.TemporaryDirectory() as temp:
   path=Path(temp)/'old.sqlite3'
   with sqlite3.connect(path) as db:
    db.executescript('''CREATE TABLE units(id INTEGER PRIMARY KEY,name TEXT UNIQUE COLLATE NOCASE);
CREATE TABLE people(id INTEGER PRIMARY KEY,name TEXT,identifier TEXT UNIQUE,kind TEXT,unit_id INTEGER,email TEXT,password_hash TEXT,active INTEGER DEFAULT 1,auth_version INTEGER DEFAULT 1,created_at TEXT);
CREATE TABLE areas(id INTEGER PRIMARY KEY,name TEXT UNIQUE,active INTEGER DEFAULT 1);
CREATE TABLE permissions(person_id INTEGER,area_id INTEGER,starts_at TEXT,ends_at TEXT,PRIMARY KEY(person_id,area_id));
CREATE TABLE access_events(id INTEGER PRIMARY KEY,person_id INTEGER,area_id INTEGER,operator_id INTEGER,allowed INTEGER,reason TEXT,distance REAL,created_at TEXT);
INSERT INTO units VALUES(1,'17');INSERT INTO areas VALUES(1,'test',1);
INSERT INTO people VALUES(1,'Admin','ADMIN','administrador',NULL,'admin@test.local','hash_preservado',1,1,'2026-10-08T00:00:00Z');
INSERT INTO access_events VALUES(1,NULL,1,1,0,'Registro anterior',NULL,'2026-10-08T00:00:00Z');''')
   app=create_app({'TESTING':True,'DATABASE':str(path)})
   with app.app_context():
    db=get_db();self.assertEqual(db.execute('SELECT password_hash FROM people').fetchone()[0],'hash_preservado');self.assertEqual(db.execute('SELECT name FROM units WHERE id=1').fetchone()[0],'Casa 17');self.assertEqual(db.execute('SELECT listed FROM areas WHERE id=1').fetchone()[0],0);self.assertEqual(db.execute('SELECT reason FROM access_events').fetchone()[0],'Registro anterior')
   self.assertEqual(len(list(Path(temp).glob('backup-antes-v2-*.sqlite3'))),1);create_app({'TESTING':True,'DATABASE':str(path)});self.assertEqual(len(list(Path(temp).glob('backup-antes-v2-*.sqlite3'))),1)

class RecognitionTest(unittest.TestCase):
 def test_threshold_and_ambiguity(self):
  a=np.eye(1,128,0,dtype='<f4').reshape(-1);b=np.eye(1,128,1,dtype='<f4').reshape(-1);rows=[{'person_id':1,'embedding':a.tobytes(),'model':MODEL_ID}]
  self.assertEqual(identify(a,rows)[0],1);self.assertIsNone(identify(b,rows)[0]);self.assertIsNone(identify(a,[])[0]);rows.append({'person_id':2,'embedding':a.tobytes(),'model':MODEL_ID});self.assertIsNone(identify(a,rows)[0])
 def test_missing_model(self):
  with tempfile.TemporaryDirectory() as temp,self.assertRaises(FaceSetupError): FaceEngine(temp).check()
 def test_real_model_in_accented_directory_and_empty_image(self):
  with tempfile.TemporaryDirectory() as temp:
   directory=Path(temp)/'Área de Trabalho'/'Modelos São João';directory.mkdir(parents=True)
   for name in ('yunet.onnx','sface.onnx'): shutil.copy2(ROOT/'models'/name,directory/name)
   engine=FaceEngine(directory);self.assertIn('executadas',engine.check());_,jpg=cv2.imencode('.jpg',np.zeros((480,640,3),np.uint8))
   with self.assertRaises(FaceInputError): engine.prepare('data:image/jpeg;base64,'+base64.b64encode(jpg).decode())
 def test_corrupt_embedding(self):
  with self.assertRaises(FaceSetupError): identify(np.zeros(128),[])

if __name__=='__main__': unittest.main(verbosity=2)
