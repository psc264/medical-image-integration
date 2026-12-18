# Medical Image Integration - EHR Simulator v1

Demo-only synthetic EHR. No real PHI, no production use. Runs EHR API and PostgreSQL via Docker Compose.

## Install

Extract archive into `/home/pc264/projects/medical-image-integration` (preserve folders).

```bash
cd /home/pc264/projects/medical-image-integration
cp .env.example .env
# Edit .env and set a long unique POSTGRES_PASSWORD (letters/numbers/symbols safe for URL; avoid @ : / # %)
chmod 600 .env
docker compose up -d --build
docker compose ps
curl -s http://localhost:8000/health
```

API docs via SSH tunnel from Windows: `ssh -L 8000:127.0.0.1:8000 pc264@YOUR_MINIPC_IP`, then open `http://localhost:8000/docs` on Windows. No API ports are exposed to the LAN by default.

## Demo

```bash
curl -s -X POST 'http://localhost:8000/api/demo/seed?count=10'
curl -s http://localhost:8000/api/patients
curl -s http://localhost:8000/api/integration/messages
```

Create an order and result using the interactive API docs. Outbox stores generated HL7 v2-style demonstration messages; delivery to a real HL7 receiver, MLLP framing, inbound ACK processing, and message retries are **not implemented yet**. They will be tested and added during integration work. No real clinical-grade HL7 conformance is claimed.

## Tests

```bash
docker compose run --rm --no-deps -e DATABASE_URL=sqlite:// ehr-api pytest -q tests
```

The runtime image does not copy tests. To run the tests use:

```bash
docker compose run --rm --no-deps -e DATABASE_URL=sqlite:// -v "$PWD/ehr/tests:/code/tests:ro" ehr-api pytest -q tests
```

## API

- `GET /health`
- `POST, GET /api/patients`; `GET /api/patients/{id}`
- `POST, GET /api/orders`; `GET /api/orders/{id}`
- `POST, GET /api/results`
- `GET /api/integration/messages`
- `GET /api/integration/status`
- `POST /api/demo/seed?count=10`

## Design notes

Patient MRN and order accession are stable identifiers for future DICOM metadata and HL7 routing. Data persists in Docker volume `ehr_db`. API has no authentication, so it binds only to localhost. This is a deliberately simplified demo, not a medical device or production EHR.
