"""Demo-only HL7 MLLP outbox worker. Uses the existing EHR SQLAlchemy models."""
import logging
import os
import socket
import time
from sqlalchemy import select
from app.main import SessionLocal, Outbox

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
log = logging.getLogger('hl7-sender')
HOST = os.getenv('HL7_HOST', 'mirth')
PORT = int(os.getenv('HL7_PORT', '6661'))
INTERVAL = max(1, int(os.getenv('HL7_POLL_SECONDS', '5')))
TIMEOUT = max(1, float(os.getenv('HL7_TIMEOUT_SECONDS', '10')))
MAX_ATTEMPTS = max(1, int(os.getenv('HL7_MAX_ATTEMPTS', '3')))


def control_id(message):
    msh = message.split('\r', 1)[0].split('|')
    if len(msh) < 10 or msh[0] != 'MSH' or not msh[9]:
        raise ValueError('Missing HL7 MSH-10 control ID')
    return msh[9]


def send_mllp(payload, host=HOST, port=PORT, timeout=TIMEOUT):
    """Send one message and validate the MLLP ACK's status and control ID."""
    expected = control_id(payload)
    frame = b'\x0b' + payload.encode('utf-8') + b'\x1c\x0d'
    with socket.create_connection((host, port), timeout=timeout) as conn:
        conn.settimeout(timeout)
        conn.sendall(frame)
        response = bytearray()
        while b'\x1c\x0d' not in response:
            part = conn.recv(4096)
            if not part:
                raise ConnectionError('Mirth closed connection before MLLP ACK')
            response.extend(part)
            if len(response) > 65536:
                raise ValueError('ACK exceeds 64 KB')
    raw = bytes(response)
    if not raw.startswith(b'\x0b'):
        raise ValueError('ACK missing MLLP start byte')
    ack = raw[1:raw.index(b'\x1c\x0d')].decode('utf-8')
    msa = next((s for s in ack.split('\r') if s.startswith('MSA|')), None)
    if not msa:
        raise ValueError('ACK missing MSA segment')
    fields = msa.split('|')
    if len(fields) < 3 or fields[2] != expected:
        raise ValueError(f'ACK control ID mismatch; expected {expected}')
    if fields[1] != 'AA':
        raise ValueError(f'Mirth rejected message: {msa}')
    return ack


def process_pending():
    """Process a bounded batch. Only one worker should run in this demo."""
    with SessionLocal() as session:
        rows = session.scalars(select(Outbox).where(Outbox.status == 'pending').order_by(Outbox.id).limit(25)).all()
        for row in rows:
            attempts = 0
            while attempts < MAX_ATTEMPTS:
                attempts += 1
                try:
                    ack = send_mllp(row.payload)
                    row.status = 'sent'
                    session.commit()
                    log.info('SENT outbox_id=%s type=%s control=%s', row.id, row.message_type, control_id(row.payload))
                    break
                except (OSError, ValueError, UnicodeError) as exc:
                    log.warning('Attempt %s/%s failed for outbox_id=%s: %s', attempts, MAX_ATTEMPTS, row.id, exc)
                    if attempts < MAX_ATTEMPTS:
                        time.sleep(2)
            else:
                row.status = 'failed'
                session.commit()
                log.error('FAILED outbox_id=%s (manual retry requires resetting status to pending)', row.id)


def main():
    log.info('HL7 sender started: %s:%s interval=%ss', HOST, PORT, INTERVAL)
    while True:
        try:
            process_pending()
        except Exception:
            log.exception('Worker batch failed; will retry next poll')
        time.sleep(INTERVAL)


if __name__ == '__main__':
    main()
