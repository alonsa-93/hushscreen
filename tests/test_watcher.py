"""scheduler/tv.py, the computer's side, with all its I/O stubbed: when the watcher opens Hushscreen (the TV coming on)
and when it must not (missed answers, the computer's clock jumping), the morning start leaving a TV that is on alone,
the pairing token's place, and the TV's certificate kept on first use. Nothing here reaches the network.

    python -m unittest discover -s tests -p "test_*.py"
"""
import os
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scheduler'))
import tv  # noqa: E402

TV_IP = '192.0.2.1'   # TEST-NET-1: never a real device, and nothing is sent to it anyway


class Stop(Exception):
    """The readings ran out: the endless watch loop ends here."""


def no_network(*args, **kwargs):
    raise AssertionError('a test tried to reach the network')


class Isolated(unittest.TestCase):
    """Every file tv.py keeps (token, certificate, log) in a folder of the test's own, and no network."""

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix='hushscreen-watcher-')
        data = os.path.join(self.dir, 'data')
        for name, value in (('DATA', data), ('TOKEN', os.path.join(data, 'token.txt')),
                            ('CERT', os.path.join(data, 'tv-certificate.txt')), ('LOG', os.path.join(data, 'tv.log')),
                            ('OLD_TOKEN', os.path.join(self.dir, 'old-token.txt')), ('HERE', self.dir),
                            ('INI', os.path.join(self.dir, 'tv.ini'))):
            p = mock.patch.object(tv, name, value)
            p.start()
            self.addCleanup(p.stop)
        for target in ('urllib.request.urlopen', 'socket.create_connection'):
            p = mock.patch(target, no_network)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch('builtins.print')   # tv.py's log lines and notes
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)


class FakeTime:
    """time for tv.py: sleep moves both clocks; jump() moves the wall clock only (the computer slept, on a system
    whose monotonic clock stops in sleep) or both (one that counts sleep)."""

    def __init__(self):
        self.wall, self.mono = 1796700000.0, 1000.0

    def time(self):
        return self.wall

    def monotonic(self):
        return self.mono

    def sleep(self, seconds):
        self.wall += seconds
        self.mono += seconds

    def jump(self, seconds, monotonic_too=False):
        self.wall += seconds
        if monotonic_too:
            self.mono += seconds

    strftime = staticmethod(__import__('time').strftime)


class WatchTest(Isolated):
    def watch(self, readings):
        """Runs `watch` over these power readings ('on', 'standby', None, or ('jump', seconds, monotonic_too) between
        two): how many times it opened Hushscreen."""
        clock, opened, queue = FakeTime(), [], list(readings)

        def power_state(ip):
            self.assertEqual(ip, TV_IP)
            while queue and isinstance(queue[0], tuple):
                clock.jump(*queue.pop(0)[1:])
            if not queue:
                raise Stop()
            return queue.pop(0)

        with mock.patch.object(tv, 'time', clock), mock.patch.object(tv, 'power_state', power_state), \
                mock.patch.object(tv, 'open_hushscreen', lambda ip: opened.append(clock.time())), \
                mock.patch.object(tv, 'log', lambda text: None):
            with self.assertRaises(Stop):
                tv.watch(TV_IP)
        return len(opened)

    def test_missed_answers_are_not_the_tv_coming_on(self):
        # The TV on all along; two answers missed (Wi-Fi, the computer busy): opening Hushscreen then would cover Netflix.
        self.assertEqual(self.watch(['on', 'on', 'on', None, None, 'on', 'on']), 0)
        self.assertEqual(self.watch(['on'] + [None] * 5 + ['on']), 0)

    def test_standby_then_on_opens_it(self):
        self.assertEqual(self.watch(['on', 'standby', 'standby', 'on', 'on']), 1)
        self.assertEqual(self.watch(['standby', 'standby', 'standby', 'on']), 1, 'from the start')

    def test_one_standby_reading_is_not_enough(self):
        self.assertEqual(self.watch(['on', 'standby', 'on']), 0)

    def test_a_tv_whose_server_sleeps_in_standby(self):
        # No answer at all for a while (a TV that turns its network off in standby), then on.
        self.assertEqual(self.watch(['on'] + [None] * 6 + ['on']), 1)

    def test_clock_jump_is_not_a_power_cycle(self):
        # The computer slept 8 hours with the TV on; it wakes, the network comes back slowly, and the TV is still on.
        night = 8 * 3600
        self.assertEqual(self.watch(['on', 'on', ('jump', night, False)] + [None] * 8 + ['on', 'on']), 0)
        self.assertEqual(self.watch(['on', 'on', ('jump', night, True)] + [None] * 8 + ['on', 'on']), 0,
                         'a monotonic clock that counts sleep')
        self.assertEqual(self.watch(['on', ('jump', night, False), 'on']), 0)
        # The clock set back an hour, or forward.
        self.assertEqual(self.watch(['on', ('jump', -3600, False), None, None, None, None, None, None, None, 'on']), 0)

    def test_after_a_jump_standby_still_counts(self):
        self.assertEqual(self.watch(['on', ('jump', 8 * 3600, False), 'standby', 'standby', 'on']), 1)

    def test_clock_jumped(self):
        self.assertFalse(tv.clock_jumped((0, 0), (5, 5)), 'a reading that waited out its timeout')
        self.assertTrue(tv.clock_jumped((0, 0), (3600, 2)), 'the wall clock alone moved an hour')
        self.assertTrue(tv.clock_jumped((0, 0), (3600, 3600)), 'an hour passed between two readings')
        self.assertTrue(tv.clock_jumped((3600, 0), (2, 2)), 'set back')


class MorningTest(Isolated):
    def test_a_tv_already_on_is_left_alone(self):
        done = []
        with mock.patch.object(tv, 'power_state', lambda ip: 'on'), \
                mock.patch.object(tv, 'settings', lambda: {'ip': TV_IP, 'mac': '', 'volume': 15, 'youtube': ''}), \
                mock.patch.object(tv, 'turn_on', lambda ip, mac: done.append('turn_on')), \
                mock.patch.object(tv, 'set_volume', lambda ip, v: done.append('volume')), \
                mock.patch.object(tv, 'open_hushscreen', lambda ip: done.append('open')), \
                mock.patch.object(tv, 'open_youtube', lambda ip, link: done.append('youtube')), \
                mock.patch.object(tv.time, 'sleep', lambda s: done.append('sleep')), \
                mock.patch.object(sys, 'argv', ['tv.py', 'morning']):
            tv.main()
        self.assertEqual(done, [])
        with open(tv.LOG, encoding='utf-8') as f:
            self.assertIn('already on', f.read())


class TokenTest(Isolated):
    def test_old_token_moves_out_of_the_script_folder_once(self):
        with open(tv.OLD_TOKEN, 'w') as f:
            f.write('12345678')
        tv.move_old_token()
        self.assertFalse(os.path.exists(tv.OLD_TOKEN))
        self.assertEqual(tv.read_file(tv.TOKEN), '12345678')
        tv.move_old_token()   # nothing left to move
        self.assertEqual(tv.read_file(tv.TOKEN), '12345678')

    def test_a_newer_token_wins(self):
        tv.private_file(tv.TOKEN, 'new')
        with open(tv.OLD_TOKEN, 'w') as f:
            f.write('old')
        tv.move_old_token()
        self.assertEqual(tv.read_file(tv.TOKEN), 'new')
        self.assertTrue(os.path.exists(tv.OLD_TOKEN), 'left for the person to delete')

    def test_default_place_is_outside_the_repository(self):
        data = os.path.abspath(tv_data_default())
        self.assertFalse(data.startswith(os.path.abspath(ROOT) + os.sep), data)
        self.assertIn(os.path.basename(data), ('Hushscreen', '.hushscreen'))


def tv_data_default():
    """DATA as tv.py works it out, without the test's patch."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('tv_fresh', os.path.join(ROOT, 'scheduler', 'tv.py'))
    fresh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fresh)
    return fresh.DATA


class CertificateTest(Isolated):
    def test_kept_on_first_use_and_checked_after(self):
        tv.check_certificate(b'the TV', pairing=False)   # first use: kept
        tv.check_certificate(b'the TV', pairing=False)
        with self.assertRaises(tv.CertificateChanged) as e:
            tv.check_certificate(b'something else', pairing=False)
        self.assertIn('scheduler/tv.py pair', str(e.exception))
        tv.check_certificate(b'something else', pairing=True)   # pair: the person trusts the new one
        tv.check_certificate(b'something else', pairing=False)

    def remote(self, presented, pairing=False):
        """tv.remote against a stand-in TV presenting this certificate: the addresses the websocket was opened with."""
        opened = []

        class Sock:
            def getpeercert(self, binary_form=False):
                return presented

            def close(self):
                pass

        class Context:
            def __init__(self, protocol):
                pass

            def wrap_socket(self, raw, server_hostname=None):
                return Sock()

        class Ws:
            def recv(self):
                return '{"event": "ms.channel.connect", "data": {"token": "24680"}}'

            def close(self):
                pass

        websocket = types.SimpleNamespace(create_connection=lambda url, **kw: opened.append(url) or Ws())
        with mock.patch.dict(sys.modules, {'websocket': websocket}), \
                mock.patch.object(tv.ssl, 'SSLContext', Context), \
                mock.patch.object(tv.socket, 'create_connection', lambda address, timeout=None: object()):
            tv.remote(TV_IP, pairing)
        return opened

    def test_token_goes_only_to_the_certificate_kept(self):
        tv.private_file(tv.TOKEN, '13579')
        first = self.remote(b'the TV')
        self.assertEqual(len(first), 1)
        self.assertIn('token=13579', first[0])
        self.assertEqual(tv.read_file(tv.TOKEN), '24680', 'the token the TV gave back')
        with self.assertRaises(tv.CertificateChanged):
            self.remote(b'something else')   # nothing opened, so no token sent
        paired = self.remote(b'a new TV', pairing=True)
        self.assertNotIn('token=', paired[0], 'pair asks the TV afresh, without the old token')
        self.assertIn('token=24680', self.remote(b'a new TV')[0])


if __name__ == '__main__':
    unittest.main()
