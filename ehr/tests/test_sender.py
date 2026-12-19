"""Unit tests: ACK parsing using a local fake socket, no Mirth required."""
import unittest
from unittest.mock import patch
from app.sender import control_id, send_mllp

MSG = 'MSH|^~\\&|DEMOEHR|FAKEHOSPITAL|MIRTH|DEMO|20261219000000||ADT^A04|CTRL123|P|2.5.1\rPID|1||FAKE-123||Fake^Jane\r'

class FakeSocket:
    def __init__(self, data): self.data = data
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def settimeout(self, _): pass
    def sendall(self, frame): assert frame.startswith(b'\x0b') and frame.endswith(b'\x1c\x0d')
    def recv(self, _):
        value, self.data = self.data, b''
        return value

class SenderTests(unittest.TestCase):
    def test_control_id(self): self.assertEqual(control_id(MSG), 'CTRL123')
    def test_accept_ack(self):
        with patch('app.sender.socket.create_connection', return_value=FakeSocket(b'\x0bMSH|^~\\&|MIRTH\rMSA|AA|CTRL123\r\x1c\x0d')):
            self.assertIn('MSA|AA|CTRL123', send_mllp(MSG))
    def test_reject_ack(self):
        with patch('app.sender.socket.create_connection', return_value=FakeSocket(b'\x0bMSH|^~\\&|MIRTH\rMSA|AE|CTRL123\r\x1c\x0d')):
            with self.assertRaisesRegex(ValueError, 'rejected'): send_mllp(MSG)
    def test_mismatched_ack(self):
        with patch('app.sender.socket.create_connection', return_value=FakeSocket(b'\x0bMSH|^~\\&|MIRTH\rMSA|AA|WRONG\r\x1c\x0d')):
            with self.assertRaisesRegex(ValueError, 'mismatch'): send_mllp(MSG)

if __name__ == '__main__': unittest.main()
