# Medical Image Integration - Implementation Dashboard v1

React + Vite frontend, Nginx static server, and a read-only FastAPI aggregation gateway. Uses existing EHR, PillCam and Orthanc APIs. No changes to the working services and no new passwords.

## Merge into existing VS Code project

- Add new `dashboard/` folder
- Add new `dashboard-api/` folder
- Add `compose.dashboard.yaml` at repository root
- Add `README-DASHBOARD.md` at repository root

Commit and deploy via your existing Git workflow.

## Deploy on Ubuntu

```bash
cd ~/projects/medical-image-integration
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml -f compose.pillcam.yaml -f compose.pacs.yaml -f compose.ohif.yaml -f compose.dashboard.yaml config --quiet
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml -f compose.pillcam.yaml -f compose.pacs.yaml -f compose.ohif.yaml -f compose.dashboard.yaml up -d --build dashboard-api dashboard
curl -s http://127.0.0.1:3100/health
curl -s http://127.0.0.1:3100/api/overview | python3 -m json.tool
```

## Windows access

Forward port 3100 through SSH (separate PowerShell session):

```powershell
ssh -i "$HOME\.ssh\clinicalbridge_ed25519" -L 3100:127.0.0.1:3100 pc264@192.168.1.172
```

Then open `http://localhost:3100` in Windows browser. The dashboard updates every 15 seconds and supports navigation between Overview, Patient Flow, Imaging Studies and HL7 Messages.

## Expected

- EHR, PillCam and Orthanc cards should be green if their HTTP APIs respond.
- Existing synthetic patients, orders, studies and HL7 outbox messages should populate.
- PACS study count should match Orthanc `/studies`.

## Limitations

- Dashboard is **read-only**; it does not perform deployments, DICOM transfers or clinical actions.
- Mirth channel status is not queried; only EHR outbox status is shown for HL7 messages.
- The pipeline visualization represents the previously tested workflow, not an automated transaction trace.
- Study acquisition and PACS upload remain manually triggered.
- No authentication: port 3100 is loopback-only. Never expose the dashboard to the public internet or use real patient information.
- Uses npm install during Docker build; pin a package-lock.json after first successful install for stronger reproducibility.
