"""Servidor de teste com banco descartável. Execute da raiz da v2."""
import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import create_app
from database import get_db
from werkzeug.security import generate_password_hash
from waitress import serve
with tempfile.TemporaryDirectory() as temp:
 app=create_app({'TESTING':True,'DATABASE':str(Path(temp)/'browser.sqlite3')})
 with app.app_context():
  db=get_db();db.execute("INSERT INTO people(id,name,identifier,kind,email,password_hash) VALUES (1,'Administrador de teste','TEST-1','administrador','admin@test.local',?)",(generate_password_hash('TestPassword123!'),));db.commit()
 print('Servidor descartável em http://127.0.0.1:5001',flush=True)
 serve(app,host='127.0.0.1',port=5001)
