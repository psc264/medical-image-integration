import os
import tempfile
os.environ['PILLCAM_DATABASE_URL']='sqlite:///' + tempfile.mktemp(suffix='.db')
os.environ['STUDY_DIR']=tempfile.mkdtemp()
from fastapi.testclient import TestClient
from pydicom import dcmread
from pathlib import Path
from app.main import app

def test_workflow():
    with TestClient(app) as c:
        assert c.get('/health').status_code==200
        p={'mrn':'FAKE-TEST123','first_name':'Jane','last_name':'Notreal','dob':'1980-01-01'}
        assert c.post('/api/patients',json=p).status_code==201
        assert c.post('/api/patients',json=p).status_code==201
        order=c.post('/api/orders',json={'mrn':p['mrn'],'accession':'ACC-DEMO1'})
        assert order.status_code==201
        sid=order.json()['id']
        result=c.post(f'/api/studies/{sid}/acquire?frames=3')
        assert result.status_code==200
        assert result.json()['frames']==3
        paths=sorted(Path(os.environ['STUDY_DIR'],str(sid)).glob('*.dcm'))
        assert len(paths)==3
        ds=dcmread(paths[0]);assert ds.PatientID==p['mrn'];assert ds.AccessionNumber=='ACC-DEMO1'
        assert ds.pixel_array.shape==(128,128,3)
