"""tizen/install.py when the TV goes quiet or drops the connection half-way: one clear line, not a traceback. The TV is a
stand-in socket here; nothing reaches the network.

    python -m unittest discover -s tests -p "test_*.py"
"""
import os
import socket
import struct
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tizen'))
import install  # noqa: E402

TV_IP = '192.0.2.1'   # TEST-NET-1


def packet(cmd, arg0, arg1, data=b''):
    c = struct.unpack('<I', cmd)[0]
    return struct.pack('<6I', c, arg0, arg1, len(data), sum(data) & 0xFFFFFFFF, c ^ 0xFFFFFFFF) + data


class QuietTv:
    """Answers SDB's CONNECT, then `after` happens at the next read: a timeout, or the connection dropped."""

    def __init__(self, after):
        self.replies, self.after = [packet(b'CNXN', 0x01000000, 4096, b'device::model:test\0')], after

    def sendall(self, data):
        pass

    def recv(self, n):
        if self.replies:
            return self.replies.pop(0)
        if self.after == 'timeout':
            raise socket.timeout('timed out')
        return b''   # closed

    def settimeout(self, seconds):
        pass


class InstallErrorsTest(unittest.TestCase):
    def run_install(self, after):
        def connect(address, timeout=None):
            self.assertEqual(address, (TV_IP, install.PORT))
            return QuietTv(after)

        with mock.patch('socket.create_connection', connect), \
                mock.patch.object(sys, 'argv', ['install.py', TV_IP, '--uninstall']):
            with self.assertRaises(SystemExit) as e:
                install.main()
        return str(e.exception.code)

    def test_timeout_is_one_line(self):
        message = self.run_install('timeout')
        self.assertIn('broke off', message)
        self.assertIn('timed out', message)
        self.assertNotIn('\n', message)

    def test_dropped_connection_is_one_line(self):
        message = self.run_install('closed')
        self.assertIn('broke off', message)
        self.assertIn('closed the connection', message)
        self.assertNotIn('\n', message)


if __name__ == '__main__':
    unittest.main()
