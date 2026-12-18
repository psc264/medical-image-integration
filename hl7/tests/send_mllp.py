"""Send a synthetic HL7 message via MLLP and display the ACK. Standard library only."""
import argparse
import socket
import sys
from datetime import datetime, timezone

parser = argparse.ArgumentParser()
parser.add_argument('--host', default='127.0.0.1')
parser.add_argument('--port', type=int, default=6661)
parser.add_argument('--timeout', type=float, default=10)
args = parser.parse_args()
stamp = datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')
msg = (f'MSH|^~\\&|DEMOEHR|FAKEHOSPITAL|MIRTH|DEMO|{stamp}||ADT^A04|DEMO12345|P|2.5.1\r'
       'PID|1||FAKE-TEST123^^^FAKEHOSPITAL^MR||Notreal^Jane||19800101\r')
frame = b'\x0b' + msg.encode('ascii') + b'\x1c\x0d'
try:
    with socket.create_connection((args.host, args.port), timeout=args.timeout) as sock:
        sock.settimeout(args.timeout)
        sock.sendall(frame)
        received = b''
        while b'\x1c\x0d' not in received:
            chunk = sock.recv(4096)
            if not chunk:
                break
            received += chunk
    print('Received:', repr(received))
    if b'MSA|AA|' in received:
        print('PASS: HL7 application accept ACK')
    else:
        print('No AA ACK received; check channel and server logs')
        sys.exit(1)
except (OSError, TimeoutError) as exc:
    print(f'Connection failed: {exc}', file=sys.stderr)
    sys.exit(2)
