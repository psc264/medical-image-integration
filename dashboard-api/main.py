"""Read-only aggregation gateway for the synthetic medical integration demo."""
import asyncio
import os
from datetime import datetime, timezone
from fastapi import FastAPI
import httpx

app = FastAPI(title='Medical Image Integration Dashboard API', version='1.0')
EHR = os.getenv('EHR_URL', 'http://ehr-api:8000')
PILLCAM = os.getenv('PILLCAM_URL', 'http://pillcam-sim:8000')
ORTHANC = os.getenv('ORTHANC_URL', 'http://orthanc:8042')

async def read(client, url):
    try:
        response = await client.get(url)
        response.raise_for_status()
        return response.json(), None
    except (httpx.HTTPError, ValueError) as exc:
        return None, str(exc)[:180]

@app.get('/health')
def health():
    return {'status': 'ok', 'synthetic_only': True}

@app.get('/api/overview')
async def overview():
    targets = {
        'ehr': EHR + '/health',
        'pillcam': PILLCAM + '/health',
        'pacs': ORTHANC + '/system',
        'ehr_patients': EHR + '/api/patients',
        'ehr_orders': EHR + '/api/orders',
        'ehr_messages': EHR + '/api/integration/messages',
        'pillcam_patients': PILLCAM + '/api/patients',
        'pillcam_studies': PILLCAM + '/api/studies',
        'pacs_studies': ORTHANC + '/studies',
    }
    async with httpx.AsyncClient(timeout=5.0, trust_env=False) as client:
        results = await asyncio.gather(*(read(client, url) for url in targets.values()))
    data = dict(zip(targets.keys(), results))
    def records(key):
        result, _ = data[key]
        return result if isinstance(result, list) else []
    services = {}
    for key, label in [('ehr','EHR API'), ('pillcam','PillCam Simulator'), ('pacs','Orthanc PACS')]:
        payload, error = data[key]
        services[key] = {'name':label,'healthy':error is None, 'error':error}
    patients = records('ehr_patients')
    orders = records('ehr_orders')
    messages = records('ehr_messages')
    studies = records('pillcam_studies')
    pacs_ids = records('pacs_studies')
    return {
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'synthetic_only': True,
        'services': services,
        'counts': {'patients':len(patients), 'orders':len(orders), 'hl7_messages':len(messages),
                   'pillcam_studies':len(studies), 'pacs_studies':len(pacs_ids)},
        'patients':patients[-50:], 'orders':orders[-50:], 'messages':[
            {'id':m.get('id'), 'type':m.get('type'), 'status':m.get('status'),
             'control_id':m.get('payload','').split('\r')[0].split('|')[9] if len(m.get('payload','').split('\r')[0].split('|'))>9 else None}
            for m in messages[-50:]],
        'pillcam_patients':records('pillcam_patients'),
        'studies':studies[-50:], 'pacs_study_ids':pacs_ids,
        'warnings':[{'source':key, 'error':error} for key,(_,error) in data.items() if error],
        'note':'Read-only demonstration. Mirth channel health is not queried; HL7 status reflects EHR outbox only.'
    }
