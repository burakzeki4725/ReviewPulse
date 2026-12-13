from fastapi.testclient import TestClient
from backend.main import app
from backend import database

def test_demo(tmp_path, monkeypatch):
    monkeypatch.setattr(database,'DB',tmp_path/'test.db')
    with TestClient(app) as c:
        assert c.get('/health').json()['mode']=='demo'
        assert len(c.get('/api/projects/1/reviews').json())==3
        assert c.get('/api/projects/1/tasks').json()[0]['status']=='To Do'
        assert c.patch('/api/projects/1/tasks/1/status',json={'status':'Resolved'}).status_code==200
        assert c.get('/api/projects/1/tasks').json()[0]['status']=='Resolved'
        assert c.patch('/api/projects/1/tasks/1/status',json={'status':'invalid'}).status_code==422
        assert c.patch('/api/projects/1/tasks/999/status',json={'status':'To Do'}).status_code==404
