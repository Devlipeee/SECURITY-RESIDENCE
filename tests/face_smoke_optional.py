"""Ensaio real com duas imagens estáticas públicas do scikit-image (opcional).
Não mede generalização: a consulta conhecida deriva da mesma foto do cadastro.
"""
import base64,json,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import cv2
from skimage import data
from werkzeug.security import generate_password_hash
from app import create_app
from database import get_db

def photo(image):
    ok,jpg=cv2.imencode('.jpg',image)
    assert ok
    return 'data:image/jpeg;base64,'+base64.b64encode(jpg).decode()

with tempfile.TemporaryDirectory() as temp:
    app=create_app({'TESTING':True,'DATABASE':str(Path(temp)/'test.sqlite3')})
    with app.app_context():
        db=get_db();hashed=generate_password_hash('SmokePassword123!')
        db.execute("INSERT INTO people(id,name,identifier,kind,email,password_hash) VALUES(1,'Admin','ADM','administrador','admin@test.local',?)",(hashed,))
        db.execute("INSERT INTO people(id,name,identifier,kind,unit_id,email,password_hash) VALUES(2,'Responsável','MOR','morador',1,'morador@test.local',?)",(hashed,))
        db.execute("INSERT INTO people(id,name,identifier,kind,unit_id,owner_id) VALUES(3,'Participante de ensaio','VIS','visitante',1,2)")
        db.execute("INSERT INTO permissions(person_id,area_id,starts_at,ends_at,created_by) VALUES(3,1,'2020-01-01T00:00:00Z','2099-01-01T00:00:00Z',2)");db.commit()
    client=app.test_client();client.get('/login')
    with client.session_transaction() as s: csrf=s['csrf']
    client.post('/login',data={'email':'admin@test.local','password':'SmokePassword123!','csrf':csrf})
    with client.session_transaction() as s: csrf=s['csrf']
    headers={'X-CSRF-Token':csrf}
    image=cv2.resize(cv2.cvtColor(data.astronaut(),cv2.COLOR_RGB2BGR),(800,800))
    enrolled=client.post('/api/faces/3',json={'frame':photo(image),'acknowledged':True},headers=headers)
    assert enrolled.status_code==200,enrolled.json
    query=photo(cv2.convertScaleAbs(image,alpha=.96,beta=4))
    allowed=client.post('/api/access',json={'frame':query,'area_id':1},headers=headers).json
    denied=client.post('/api/access',json={'frame':query,'area_id':2},headers=headers).json
    unknown_photo=cv2.cvtColor(cv2.resize(data.camera(),(1024,1024)),cv2.COLOR_GRAY2BGR)
    unknown=client.post('/api/access',json={'frame':photo(unknown_photo),'area_id':1},headers=headers).json
    assert allowed['allowed'],allowed
    assert not denied['allowed'] and denied['person']=='Participante de ensaio',denied
    assert not unknown['allowed'] and unknown['person'] is None,unknown
    with app.app_context():
        db=get_db();assert db.execute('SELECT COUNT(*) FROM face_profiles').fetchone()[0]==1
        assert db.execute('SELECT COUNT(*) FROM access_events').fetchone()[0]==3
        scores=[dict(r) for r in db.execute('SELECT allowed,similarity,reason FROM access_events ORDER BY id')]
    print(json.dumps({'result':'PASS','engine':'YuNet + SFace reais, sem mocks','enrollment_images':1,'allowed':allowed,'denied_area':denied,'other_photo':unknown,'events':scores,'limitation':'Imagens estáticas scikit-image astronaut e camera. Consulta conhecida deriva do cadastro. Não mede acurácia nem webcam física.'},ensure_ascii=False,indent=2))
