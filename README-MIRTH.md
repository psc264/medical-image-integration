# Mirth Connect Integration Stage

This additive package introduces Mirth 4.5.2 with its own PostgreSQL database. It does **not** modify the working EHR, and it does **not** automatically deploy a Mirth channel. That configuration will be the next validation step once the server is confirmed operational.

## Configuration

Append a new, different password to the existing local `.env` file (do not commit):

```
MIRTH_DB_PASSWORD=choose_a_long_alphanumeric_password
```

## Start

```
docker compose -f compose.yaml -f compose.mirth.yaml config --quiet
docker compose -f compose.yaml -f compose.mirth.yaml up -d mirth-db mirth
docker compose -f compose.yaml -f compose.mirth.yaml ps
docker compose -f compose.yaml -f compose.mirth.yaml logs --tail=50 mirth
```

Mirth may take a while to initialize. Check `curl -k -I https://127.0.0.1:8443` for HTTP response. It may return a redirect or error code, but a TLS/HTTP response establishes that the server is listening.

Access the administrator interface through an SSH tunnel from Windows, not by exposing the admin port to your network.

## Planned channel

- Name: `DEMO_EHR_ADT_RECEIVER`
- Source: TCP Listener / HL7 v2.x / MLLP, port 6661
- Response: HL7 ACK on same connection
- Message validation: MSH and PID presence; control ID; synthetic patient MRN
- Destination: channel storage for review (no outbound destination initially)
- Test tool: `python3 hl7/tests/send_mllp.py`

The test tool is intentionally for the **next** step, after the channel exists. Before then, a connection refusal or timeout is expected.

## Notes

Mirth 4.5.2 is an older, unmaintained open-source version. Keep ports bound to loopback and use synthetic data only. This is a demo, not a production deployment. Do not run `docker compose down -v`, which removes named data volumes.
