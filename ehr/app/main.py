"""Synthetic EHR demo. Never use with real patient information."""
import os
import random
import uuid
from datetime import date, datetime, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, String, Date, DateTime, ForeignKey, Text, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, Session, sessionmaker

DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///./ehr.db')
engine = create_engine(DATABASE_URL, pool_pre_ping=True, connect_args={'check_same_thread': False} if DATABASE_URL.startswith('sqlite') else {})
SessionLocal = sessionmaker(bind=engine)
class Base(DeclarativeBase): pass
class Patient(Base):
    __tablename__ = 'patients'
    id: Mapped[int] = mapped_column(primary_key=True)
    mrn: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80))
    dob: Mapped[date] = mapped_column(Date)
    orders: Mapped[list['Order']] = relationship(back_populates='patient')
class Order(Base):
    __tablename__ = 'orders'
    id: Mapped[int] = mapped_column(primary_key=True)
    accession: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey('patients.id'))
    procedure: Mapped[str] = mapped_column(String(120), default='Capsule endoscopy')
    status: Mapped[str] = mapped_column(String(40), default='ordered')
    patient: Mapped[Patient] = relationship(back_populates='orders')
class Result(Base):
    __tablename__ = 'results'
    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey('orders.id'), unique=True)
    report: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
class Outbox(Base):
    __tablename__ = 'outbox'
    id: Mapped[int] = mapped_column(primary_key=True)
    message_type: Mapped[str] = mapped_column(String(20))
    payload: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default='pending')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

class PatientIn(BaseModel):
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    dob: date
class OrderIn(BaseModel):
    patient_id: int
    procedure: str = 'Capsule endoscopy'
class ResultIn(BaseModel):
    order_id: int
    report: str = Field(min_length=1)

def db():
    with SessionLocal() as session: yield session

def hl7_field(value):
    return str(value).replace('\\', '\\E\\').replace('|', '\\F\\').replace('^', '\\S\\').replace('~', '\\R\\').replace('&', '\\T\\').replace('\r', ' ').replace('\n', ' ')
def message(kind, patient, order=None, report=None):
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')
    control = uuid.uuid4().hex[:16]
    header = f'MSH|^~\\&|DEMOEHR|FAKEHOSPITAL|INTEGRATION|DEMO|{stamp}||{kind}|{control}|P|2.5.1'
    pid = f'PID|1||{hl7_field(patient.mrn)}^^^FAKEHOSPITAL^MR||{hl7_field(patient.last_name)}^{hl7_field(patient.first_name)}||{patient.dob:%Y%m%d}'
    segments = [header, pid]
    if order:
        segments.append(f'ORC|NW|{hl7_field(order.accession)}')
        segments.append(f'OBR|1|{hl7_field(order.accession)}||CAPENDO^Capsule Endoscopy^L')
    if report:
        segments.append(f'OBX|1|TX|REPORT^Procedure report^L||{hl7_field(report)}||||||F')
    return '\r'.join(segments) + '\r'

def queue(session, kind, patient, order=None, report=None):
    item = Outbox(message_type=kind, payload=message(kind, patient, order, report))
    session.add(item)
    return item

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    yield
app = FastAPI(title='Synthetic Endoscopy EHR', version='1.0.0', lifespan=lifespan, description='DEMO ONLY: synthetic data; not a clinical EHR')

@app.get('/health')
def health(): return {'status':'ok', 'synthetic_only':True}
@app.post('/api/patients', status_code=201)
def create_patient(data: PatientIn, session: Session=Depends(db)):
    p = Patient(mrn='FAKE-'+uuid.uuid4().hex[:10].upper(), **data.model_dump())
    session.add(p); session.flush(); queue(session, 'ADT^A04', p); session.commit(); session.refresh(p)
    return patient_dict(p)
def patient_dict(p): return {'id':p.id,'mrn':p.mrn,'first_name':p.first_name,'last_name':p.last_name,'dob':p.dob}
@app.get('/api/patients')
def patients(session: Session=Depends(db)): return [patient_dict(p) for p in session.scalars(select(Patient).order_by(Patient.id)).all()]
@app.get('/api/patients/{patient_id}')
def patient(patient_id:int, session:Session=Depends(db)):
    p=session.get(Patient,patient_id)
    if not p: raise HTTPException(404,'Patient not found')
    return patient_dict(p)
@app.post('/api/orders', status_code=201)
def create_order(data:OrderIn, session:Session=Depends(db)):
    p=session.get(Patient,data.patient_id)
    if not p: raise HTTPException(404,'Patient not found')
    o=Order(accession='ACC-'+uuid.uuid4().hex[:10].upper(),**data.model_dump())
    session.add(o); session.flush(); queue(session,'ORM^O01',p,o); session.commit(); session.refresh(o)
    return order_dict(o)
def order_dict(o): return {'id':o.id,'accession':o.accession,'patient_id':o.patient_id,'procedure':o.procedure,'status':o.status}
@app.get('/api/orders')
def orders(session:Session=Depends(db)): return [order_dict(o) for o in session.scalars(select(Order).order_by(Order.id)).all()]
@app.get('/api/orders/{order_id}')
def order(order_id:int,session:Session=Depends(db)):
    o=session.get(Order,order_id)
    if not o: raise HTTPException(404,'Order not found')
    return order_dict(o)
@app.post('/api/results',status_code=201)
def create_result(data:ResultIn,session:Session=Depends(db)):
    o=session.get(Order,data.order_id)
    if not o: raise HTTPException(404,'Order not found')
    if session.scalar(select(Result).where(Result.order_id==o.id)): raise HTTPException(409,'Result already exists')
    r=Result(**data.model_dump()); session.add(r); o.status='completed'; queue(session,'ORU^R01',o.patient,o,data.report)
    session.commit();session.refresh(r)
    return {'id':r.id,'order_id':r.order_id,'report':r.report}
@app.get('/api/results')
def results(session:Session=Depends(db)):
    return [{'id':r.id,'order_id':r.order_id,'report':r.report} for r in session.scalars(select(Result).order_by(Result.id)).all()]
@app.get('/api/integration/messages')
def messages(session:Session=Depends(db)):
    return [{'id':m.id,'type':m.message_type,'status':m.status,'payload':m.payload} for m in session.scalars(select(Outbox).order_by(Outbox.id)).all()]
@app.get('/api/integration/status')
def integration_status(session:Session=Depends(db)):
    return {'mode':'outbox_only','pending':len(session.scalars(select(Outbox).where(Outbox.status=='pending')).all()),'connected':False}
@app.post('/api/demo/seed')
def seed(count:int=10,session:Session=Depends(db)):
    if count<1 or count>100: raise HTTPException(422,'count must be between 1 and 100')
    first=['Jane','John','Sally','Bob','Betty','Frank','Nancy','Walter','Ada','Harry']
    last=['Fake','Phony','Notreal','Pretend','Bogus','Fictitious','Makebelieve','Imaginary','Fabricated','Noperson']
    created=[]
    for i in range(count):
        p=Patient(mrn='FAKE-'+uuid.uuid4().hex[:10].upper(),first_name=first[i%len(first)],last_name=last[(i+random.randrange(len(last)))%len(last)],dob=date(1960+i%40,1+i%12,1+i%28))
        session.add(p);session.flush();queue(session,'ADT^A04',p);created.append(patient_dict(p))
    session.commit()
    return {'created':len(created),'patients':created,'notice':'SYNTHETIC TEST DATA ONLY'}
