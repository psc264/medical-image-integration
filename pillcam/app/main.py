"""Independent synthetic capsule endoscopy workstation. No real medical data."""
import os
import uuid
import socket
from datetime import date, datetime, timezone
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, String, Date, ForeignKey, select, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session, sessionmaker

DATABASE_URL = os.getenv('PILLCAM_DATABASE_URL', 'sqlite:///./pillcam.db')
engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args={'check_same_thread': False} if DATABASE_URL.startswith('sqlite') else {})
SessionLocal = sessionmaker(bind=engine)
STUDY_DIR = Path(os.getenv('STUDY_DIR', '/data/studies'))
class Base(DeclarativeBase): pass
class Patient(Base):
    __tablename__ = 'patients'
    id: Mapped[int] = mapped_column(primary_key=True)
    mrn: Mapped[str] = mapped_column(String(64), unique=True)
    first_name: Mapped[str] = mapped_column(String(100))
    last_name: Mapped[str] = mapped_column(String(100))
    dob: Mapped[date] = mapped_column(Date)
class Study(Base):
    __tablename__ = 'studies'
    id: Mapped[int] = mapped_column(primary_key=True)
    accession: Mapped[str] = mapped_column(String(64), unique=True)
    mrn: Mapped[str] = mapped_column(String(64), ForeignKey('patients.mrn'))
    procedure: Mapped[str] = mapped_column(String(150), default='Capsule endoscopy')
    status: Mapped[str] = mapped_column(String(30), default='ordered')
    study_uid: Mapped[str] = mapped_column(String(100), unique=True)

class PatientIn(BaseModel):
    mrn: str = Field(min_length=1, max_length=64)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    dob: date
class OrderIn(BaseModel):
    mrn: str
    accession: str
    procedure: str = 'Capsule endoscopy'

def db():
    with SessionLocal() as s: yield s

def patient_dict(p): return {'mrn':p.mrn,'first_name':p.first_name,'last_name':p.last_name,'dob':p.dob}
def study_dict(s): return {'id':s.id,'mrn':s.mrn,'accession':s.accession,'procedure':s.procedure,'status':s.status,'study_uid':s.study_uid}

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    STUDY_DIR.mkdir(parents=True, exist_ok=True)
    yield
app = FastAPI(title='Synthetic PillCam Workstation', version='1.0.0', lifespan=lifespan)
@app.get('/health')
def health(): return {'status':'ok','synthetic_only':True}
@app.get('/api/patients')
def patients(s:Session=Depends(db)): return [patient_dict(p) for p in s.scalars(select(Patient).order_by(Patient.id)).all()]
@app.post('/api/patients',status_code=201)
def add_patient(data:PatientIn,s:Session=Depends(db)):
    p=s.scalar(select(Patient).where(Patient.mrn==data.mrn))
    if p:
        if patient_dict(p) != data.model_dump(): raise HTTPException(409,'MRN already exists with different demographics')
        return patient_dict(p)
    p=Patient(**data.model_dump());s.add(p);s.commit();return patient_dict(p)
@app.get('/api/studies')
def studies(s:Session=Depends(db)): return [study_dict(x) for x in s.scalars(select(Study).order_by(Study.id)).all()]
@app.get('/api/studies/{study_id}')
def get_study(study_id:int,s:Session=Depends(db)):
    x=s.get(Study,study_id)
    if not x: raise HTTPException(404,'Study not found')
    return study_dict(x)
@app.post('/api/orders',status_code=201)
def add_order(data:OrderIn,s:Session=Depends(db)):
    if not s.scalar(select(Patient).where(Patient.mrn==data.mrn)): raise HTTPException(404,'Register patient first')
    x=s.scalar(select(Study).where(Study.accession==data.accession))
    if x:
        if x.mrn!=data.mrn: raise HTTPException(409,'Accession already assigned to another patient')
        return study_dict(x)
    from pydicom.uid import generate_uid
    x=Study(**data.model_dump(),study_uid=generate_uid());s.add(x);s.commit();s.refresh(x);return study_dict(x)

@app.post('/api/studies/{study_id}/acquire')
def acquire(study_id:int,frames:int=5,s:Session=Depends(db)):
    if frames<1 or frames>30: raise HTTPException(422,'frames must be 1-30')
    x=s.get(Study,study_id)
    if not x: raise HTTPException(404,'Study not found')
    p=s.scalar(select(Patient).where(Patient.mrn==x.mrn))
    from pydicom.dataset import FileDataset, FileMetaDataset
    from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage, generate_uid
    import numpy as np
    folder=STUDY_DIR / str(x.id)
    folder.mkdir(parents=True,exist_ok=True)
    series_uid=generate_uid()
    for i in range(frames):
        path=folder / f'frame-{i+1:03d}.dcm'
        meta=FileMetaDataset();meta.MediaStorageSOPClassUID=SecondaryCaptureImageStorage
        meta.MediaStorageSOPInstanceUID=generate_uid();meta.TransferSyntaxUID=ExplicitVRLittleEndian
        meta.ImplementationClassUID=generate_uid()
        ds=FileDataset(str(path),{},file_meta=meta,preamble=b'\0'*128)
        ds.SOPClassUID=meta.MediaStorageSOPClassUID;ds.SOPInstanceUID=meta.MediaStorageSOPInstanceUID
        ds.PatientName=f'{p.last_name}^{p.first_name}';ds.PatientID=p.mrn;ds.PatientBirthDate=p.dob.strftime('%Y%m%d')
        ds.StudyInstanceUID=x.study_uid;ds.SeriesInstanceUID=series_uid
        ds.StudyID=str(x.id);ds.AccessionNumber=x.accession;ds.Modality='OT'
        ds.SeriesNumber=1;ds.InstanceNumber=i+1
        ds.ConversionType='SYN';ds.ImageType=['DERIVED','SECONDARY']
        ds.StudyDescription='SYNTHETIC Capsule Endoscopy Demo'
        ds.SeriesDescription='Generated synthetic frames, not clinical images'
        ds.ContentDate=datetime.now(timezone.utc).strftime('%Y%m%d')
        ds.ContentTime=datetime.now(timezone.utc).strftime('%H%M%S')
        ds.Rows=128;ds.Columns=128;ds.SamplesPerPixel=3;ds.PhotometricInterpretation='RGB'
        ds.PlanarConfiguration=0;ds.BitsAllocated=8;ds.BitsStored=8;ds.HighBit=7;ds.PixelRepresentation=0
        yy,xx=np.indices((128,128))
        image=np.zeros((128,128,3),dtype=np.uint8)
        image[:,:,0]=((xx+i*11)%128+70).astype('uint8')
        image[:,:,1]=((yy*2+i*17)%100+35).astype('uint8')
        image[:,:,2]=((xx+yy+i*9)%70+25).astype('uint8')
        ds.PixelData=image.tobytes();ds.save_as(path,write_like_original=False)
    x.status='acquired';s.commit()
    return {'study':study_dict(x),'frames':frames,'directory':str(folder),'notice':'SYNTHETIC GENERATED IMAGES ONLY'}

@app.get('/api/studies/{study_id}/files')
def study_files(study_id:int,s:Session=Depends(db)):
    if not s.get(Study,study_id): raise HTTPException(404,'Study not found')
    return {'files':[p.name for p in sorted((STUDY_DIR/str(study_id)).glob('*.dcm'))]}
