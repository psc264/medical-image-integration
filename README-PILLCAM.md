# Synthetic PillCam Simulator v1

Independent demo workstation, not Medtronic software. No real patients, actual PillCam data, or diagnostic images.

## Contents
- `pillcam/app/main.py`: FastAPI patient/order/study API and synthetic DICOM secondary-capture frame generator
- `pillcam/Dockerfile`, `requirements.txt`: container image
- `pillcam/tests/test_workflow.py`: functional test
- `compose.pillcam.yaml`: additive Compose overlay

## Install
Merge files into repository root in VS Code. This adds a new `pillcam/` directory and does not replace `ehr/`.

Add a third password to Ubuntu's local `.env`:

```
PILLCAM_DB_PASSWORD=your_new_alphanumeric_password
```

Deploy through Git. From project root on Ubuntu:

```bash
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml -f compose.pillcam.yaml config --quiet
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml -f compose.pillcam.yaml up -d --build pillcam-db pillcam-sim
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml -f compose.pillcam.yaml ps
curl -s http://localhost:8010/health
```

Use an SSH tunnel to access the interactive API documentation from Windows at localhost port 8010.

## Example test workflow

```bash
curl -s -X POST http://localhost:8010/api/patients -H 'Content-Type: application/json' -d '{"mrn":"FAKE-DEMO1","first_name":"Jane","last_name":"Notreal","dob":"1980-01-01"}'
curl -s -X POST http://localhost:8010/api/orders -H 'Content-Type: application/json' -d '{"mrn":"FAKE-DEMO1","accession":"ACC-DEMO1","procedure":"Capsule endoscopy"}'
curl -s -X POST 'http://localhost:8010/api/studies/1/acquire?frames=5'
curl -s http://localhost:8010/api/studies/1/files
```

## Tests

```bash
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml -f compose.pillcam.yaml run --rm --no-deps -e PILLCAM_DATABASE_URL=sqlite:////tmp/pillcam-test.db -v "$PWD/pillcam/tests:/code/tests:ro" pillcam-sim pytest -q tests
```

## Integration boundary
This v1 package exposes REST endpoints to receive patient demographics and orders, but **does not yet receive HL7 directly from Mirth**. We will configure a Mirth HTTP Sender destination and test EHR-to-Mirth-to-PillCam routing next. DICOM files are generated locally; PACS transmission and OHIF viewing come in the following milestone. Do not claim end-to-end integration yet.
