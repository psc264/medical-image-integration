# EHR to Mirth sender: demo integration

Adds a separate Docker worker using the existing EHR outbox and PostgreSQL database. Does not overwrite `ehr/app/main.py`, existing `compose.yaml`, or Mirth configuration.

## Install

Merge this archive at repository root in VS Code. Commit and deploy via your existing Git workflow.

On Ubuntu:

```bash
cd ~/projects/medical-image-integration
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml config --quiet
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml up -d --build ehr-hl7-sender
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml logs -f --tail=40 ehr-hl7-sender
```

## Expected

The worker polls EHR outbox messages, transmits each over MLLP to Mirth at `mirth:6661`, checks for an `MSA|AA|<control ID>` acknowledgment, and marks the record `sent`. Failures retry up to three times then become `failed`.

Previously queued ADT, ORM and ORU messages will all be sent. The current Mirth channel is named ADT but has no message-type filter, so it will receive all three. This is intentional for the demo and should be described as a general HL7 receiver until routing is added.

Check:

```bash
curl -s http://localhost:8000/api/integration/messages | python3 -c "import json,sys,collections; print(collections.Counter(m['status'] for m in json.load(sys.stdin)))"
```

## Test

```bash
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml run --rm --no-deps -v "$PWD/ehr/tests:/code/tests:ro" ehr-hl7-sender python -m unittest discover -s tests -p test_sender.py -v
```

## Demo limitations

- A single sender worker is assumed; do not scale this service beyond one replica.
- The worker retries on failure but a lost ACK may cause a duplicate message. It is not exactly-once delivery.
- Failed records require manual review/reset; no UI or automated dead-letter queue yet.
- The existing `/api/integration/status` endpoint still reports `outbox_only`/`connected: false` because it has not been updated; use actual message statuses and Mirth dashboard for verification.
- No real PHI. Local lab only.
