"""Upload synthetic DICOM instances from a PillCam study to Orthanc via REST.
Run inside pillcam-sim: python -m app.pacs_upload --study-id 1
"""
import argparse
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from pydicom import dcmread
from app.main import SessionLocal, Study, STUDY_DIR


def upload_study(study_id: int, base_url: str) -> dict:
    with SessionLocal() as session:
        study = session.get(Study, study_id)
        if study is None:
            raise ValueError(f'Study {study_id} not found')
        if study.status != 'acquired':
            raise ValueError(f'Study {study_id} not acquired')
        files = sorted((STUDY_DIR / str(study_id)).glob('*.dcm'))
        if not files:
            raise ValueError('No DICOM files available')
        results = []
        for path in files:
            ds = dcmread(path, stop_before_pixels=True)
            if ds.PatientID != study.mrn or ds.AccessionNumber != study.accession or ds.StudyInstanceUID != study.study_uid:
                raise ValueError(f'DICOM identifiers mismatch in {path.name}')
            req = Request(base_url.rstrip('/') + '/instances', data=path.read_bytes(),
                          headers={'Content-Type': 'application/dicom'}, method='POST')
            with urlopen(req, timeout=20) as response:
                result = json.loads(response.read().decode('utf-8'))
                if result.get('Status') not in ('Success', 'AlreadyStored'):
                    raise ValueError(f'Unexpected Orthanc response: {result}')
                results.append({'file': path.name, 'status': result['Status'], 'orthanc_id': result.get('ID')})
        return {'study_id': study_id, 'mrn': study.mrn, 'accession': study.accession,
                'uploaded': len(results), 'instances': results}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--study-id', type=int, required=True)
    parser.add_argument('--orthanc-url', default=os.getenv('ORTHANC_URL', 'http://orthanc:8042'))
    args = parser.parse_args()
    try:
        print(json.dumps(upload_study(args.study_id, args.orthanc_url), indent=2))
    except (ValueError, OSError, HTTPError, URLError) as exc:
        parser.exit(1, f'Upload failed: {exc}\n')

if __name__ == '__main__':
    main()
