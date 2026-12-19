# PACS milestone: Orthanc + PillCam DICOM upload

Adds Orthanc as a new service and a CLI uploader to the existing PillCam application. No existing files are replaced. Synthetic test data only. This demo PACS has no HTTP authentication and must remain bound to localhost, never exposed to an untrusted network.

## Merge in VS Code

- Add `compose.pacs.yaml` at repository root.
- Add `pillcam/app/pacs_upload.py` to the existing PillCam app folder.
- Commit and deploy using your normal Git workflow.

## Start PACS (Ubuntu)

```bash
cd ~/projects/medical-image-integration
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml -f compose.pillcam.yaml -f compose.pacs.yaml config --quiet
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml -f compose.pillcam.yaml -f compose.pacs.yaml up -d orthanc
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml -f compose.pillcam.yaml -f compose.pacs.yaml ps
curl -s http://127.0.0.1:8042/system | python3 -m json.tool
```

## Rebuild PillCam image to include uploader

```bash
docker compose -f compose.yaml -f compose.mirth.yaml -f compose.sender.yaml -f compose.pillcam.yaml -f compose.pacs.yaml up -d --build --no-deps pillcam-sim
```

## Upload existing Jane Fake study

```bash
docker exec medical-image-integration-pillcam-sim-1 python -m app.pacs_upload --study-id 1
curl -s http://127.0.0.1:8042/studies | python3 -m json.tool
```

Orthanc REST stores instances via POST `/instances`, and the uploader checks PatientID, AccessionNumber, and StudyInstanceUID before transmission. Re-running the uploader may report `AlreadyStored` for existing instances.

## Next milestone

Validate Orthanc's study tags, test DICOMweb retrieval, and deploy the OHIF viewer. The uploader is a command-line demo utility, not an automated medical-device export or production DICOM workflow.
