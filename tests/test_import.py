"""Importação de banco v1 sem modificar o original nem sobrescrever a v2."""
import hashlib
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from werkzeug.security import generate_password_hash,check_password_hash
import maintenance

class ImportTest(unittest.TestCase):
 def test_import_preserves_credentials_history_and_source(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);old=root/'v1.sqlite3';new=root/'v2';new.mkdir()
   with sqlite3.connect(old) as db:
    db.executescript('''CREATE TABLE units(id INTEGER PRIMARY KEY,name TEXT UNIQUE COLLATE NOCASE);
CREATE TABLE people(id INTEGER PRIMARY KEY,name TEXT,identifier TEXT UNIQUE,kind TEXT,unit_id INTEGER,email TEXT,password_hash TEXT,active INTEGER DEFAULT 1,auth_version INTEGER DEFAULT 1,created_at TEXT);
CREATE TABLE areas(id INTEGER PRIMARY KEY,name TEXT UNIQUE,active INTEGER DEFAULT 1);
CREATE TABLE permissions(person_id INTEGER,area_id INTEGER,starts_at TEXT,ends_at TEXT,PRIMARY KEY(person_id,area_id));
CREATE TABLE access_events(id INTEGER PRIMARY KEY,person_id INTEGER,area_id INTEGER,operator_id INTEGER,allowed INTEGER,reason TEXT,distance REAL,created_at TEXT);
CREATE TABLE face_samples(id INTEGER PRIMARY KEY,person_id INTEGER,image BLOB);
INSERT INTO units VALUES(1,'17');INSERT INTO areas VALUES(1,'test',1);
INSERT INTO access_events VALUES(1,NULL,1,1,0,'Registro antigo',NULL,'2026-10-08T00:00:00Z');
INSERT INTO face_samples VALUES(1,1,X'01');''')
    db.execute("INSERT INTO people VALUES(1,'Administrador','ADM','administrador',NULL,'admin@test.local',?,1,1,'2026-10-08T00:00:00Z')",(generate_password_hash('SavedPassword123!'),))
   previous=hashlib.sha256(old.read_bytes()).hexdigest()
   with patch.object(maintenance,'ROOT',new): maintenance.import_database(str(old))
   self.assertEqual(hashlib.sha256(old.read_bytes()).hexdigest(),previous)
   with sqlite3.connect(new/'instance'/'residence.sqlite3') as db:
    self.assertTrue(check_password_hash(db.execute('SELECT password_hash FROM people').fetchone()[0],'SavedPassword123!'))
    self.assertEqual(db.execute('SELECT COUNT(*) FROM access_events').fetchone()[0],1)
    self.assertEqual(db.execute('SELECT COUNT(*) FROM face_samples').fetchone()[0],0)
    self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
   with patch.object(maintenance,'ROOT',new),self.assertRaises(ValueError): maintenance.import_database(str(old))
   backups=list((new/'instance').glob('backup-antes-v2-*.sqlite3'));self.assertEqual(len(backups),1)
   with sqlite3.connect(backups[0]) as db: self.assertEqual(db.execute('SELECT COUNT(*) FROM face_samples').fetchone()[0],1)

if __name__=='__main__': unittest.main(verbosity=2)
