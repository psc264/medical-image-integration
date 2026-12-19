# OHIF Viewer: Synthetic DICOM demonstration

Adds OHIF v3.9.2 to the existing Docker stack. Orthanc is accessed through the viewer container's same-origin Nginx reverse proxy (`/dicom-web/`), so the browser never needs direct access to Docker service names or a second HTTP port.

## Add files to VS Code project

- `compose.ohif.yaml` at repository root
- `ohif/app-config.js` and `ohif/default.conf` in a new `ohif/` folder

Commit and update Ubuntu using your normal Git workflow. No `.env` changes.

## Start viewer on Ubuntu

```bash
cd ~/projects/medical-image-integration
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml -f compose.pillcam.yaml -f compose.pacs.yaml -f compose.ohif.yaml config --quiet
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml -f compose.pillcam.yaml -f compose.pacs.yaml -f compose.ohif.yaml up -d ohif
curl -I http://127.0.0.1:3000/
curl -i -H 'Accept: application/dicom+json' 'http://127.0.0.1:3000/dicom-web/studies?limit=10'
```

Expected: the viewer returns HTTP 200 and DICOMweb returns a JSON array containing the previously stored study. If either check fails, inspect logs:

```bash
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml -f compose.pillcam.yaml -f compose.pacs.yaml -f compose.ohif.yaml logs --tail=80 ohif
```

## View from Windows

Forward the viewer port using your existing SSH key (in a new PowerShell window):

```powershell
ssh -i "$HOME\.ssh\clinicalbridge_ed25519" -L 3000:127.0.0.1:3000 pc264@192.168.1.172
```

Leave the SSH tunnel running, then open http://localhost:3000 on Windows. Study list should include Jane Fake. If it doesn't, inspect browser developer console and the DICOMweb endpoint.

## Limitations

- All records and images are synthetic, not diagnostic.
- The Orthanc server has authentication disabled for this isolated demo; never publish this port or proxy to the internet.
- The DICOM objects are Secondary Capture test images. Some OHIF display modes may have limitations with these objects. Verify actual viewer rendering before claiming this milestone complete.
- OHIF version is pinned for repeatable demonstration; this is not a production deployment.
