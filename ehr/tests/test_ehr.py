import os
os.environ['DATABASE_URL']='sqlite://'
from fastapi.testclient import TestClient
from app.main import app

def test_workflow():
    with TestClient(app) as client:
        assert client.get('/health').json()['status']=='ok'
        p=client.post('/api/patients',json={'first_name':'Jane','last_name':'Fake','dob':'1980-01-01'})
        assert p.status_code==201
        patient=p.json()
        o=client.post('/api/orders',json={'patient_id':patient['id']})
        assert o.status_code==201
        r=client.post('/api/results',json={'order_id':o.json()['id'],'report':'Synthetic test report'})
        assert r.status_code==201
        msgs=client.get('/api/integration/messages').json()
        assert [m['type'] for m in msgs[-3:]]==['ADT^A04','ORM^O01','ORU^R01']
        assert patient['mrn'] in msgs[-1]['payload']
