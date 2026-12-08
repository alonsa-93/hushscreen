r"""The Samsung TV from a computer at home: Hushscreen in front whenever the TV comes on, and a morning start.

    python scheduler/tv.py pair        once: the TV asks to allow this computer (choose Allow on the TV)
    python scheduler/tv.py watch       runs all the time: whenever the TV comes on, it opens Hushscreen
    python scheduler/tv.py morning     turns the TV on, sets the volume, opens a YouTube link (or Hushscreen)
    python scheduler/tv.py off         turns the TV off (Hushscreen's own bedtime does this without a computer)
    python scheduler/tv.py status      prints what the TV says

Settings are in tv.ini beside this file (copy tv.example.ini; .gitignore keeps it out of git). The pairing token (a
key to the TV's remote control), the TV's certificate fingerprint and tv.log are kept out of this folder, which may be
synced or shared: in %LOCALAPPDATA%\Hushscreen on Windows, ~/.hushscreen elsewhere. A token.txt left beside this file
by an older version moves there the first time. Needs Python 3 and, for pair, morning and off,
`pip install websocket-client`.
"""
import base64, configparser, hashlib, json, os, shutil, socket, ssl, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
INI = os.path.join(HERE, 'tv.ini')
DATA = (os.path.join(os.environ['LOCALAPPDATA'], 'Hushscreen') if os.name == 'nt' and os.environ.get('LOCALAPPDATA')
        else os.path.join(os.path.expanduser('~'), '.hushscreen'))
TOKEN = os.path.join(DATA, 'token.txt')
CERT = os.path.join(DATA, 'tv-certificate.txt')   # the TV's certificate's SHA-256, kept at the first connection
LOG = os.path.join(DATA, 'tv.log')
OLD_TOKEN = os.path.join(HERE, 'token.txt')   # where versions before kept it
NAME = base64.b64encode(b'Hushscreen PC').decode()
HUSHSCREEN = 'HushScreen.Hushscreen'
REPAIR = 'python scheduler/tv.py pair'


def settings():
    c = configparser.ConfigParser()
    c.read(INI, encoding='utf-8')
    s = c['tv'] if 'tv' in c else {}
    if not s.get('ip'):
        sys.exit('Set the TV\'s address in %s (copy tv.example.ini).' % INI)
    return {'ip': s.get('ip').strip(), 'mac': s.get('mac', '').strip(), 'volume': int(s.get('volume', '15')),
            'youtube': s.get('youtube', '').strip()}


def private_file(path, text):
    """Writes a file only this user can read (on Windows, %LOCALAPPDATA% already is)."""
    os.makedirs(DATA, mode=0o700, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        f.write(text)


def read_file(path):
    try:
        with open(path, encoding='utf-8') as f:
            return f.read().strip()
    except OSError:
        return ''


def move_old_token():
    """Once: the token.txt an older version kept beside this file moves to DATA, out of a folder that may be synced."""
    if not os.path.exists(OLD_TOKEN):
        return
    if os.path.exists(TOKEN):
        print('An old token.txt is still in %s: the one in %s is used, and that one can be deleted.' % (HERE, DATA))
        return
    os.makedirs(DATA, mode=0o700, exist_ok=True)
    shutil.move(OLD_TOKEN, TOKEN)
    print('Moved the pairing token from %s to %s.' % (HERE, DATA))


def log(text):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + text
    print(line)
    try:
        os.makedirs(DATA, mode=0o700, exist_ok=True)
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except OSError:
        pass


def power_state(ip):
    """'on', 'standby', or None when the TV doesn't answer."""
    try:
        with urllib.request.urlopen('http://%s:8001/api/v2/' % ip, timeout=4) as r:
            return json.load(r)['device'].get('PowerState', 'on')
    except Exception:
        return None


class CertificateChanged(ConnectionError):
    """What answers at the TV's address shows another certificate than the TV did."""


def check_certificate(der, pairing):
    """Trust on first use. The TV's certificate is self-signed, so no authority vouches for it: its fingerprint is kept
    at the first connection (and again at pair), and after that only the same one is trusted. Another one may be a
    TV that was reset or replaced, or another device on the network answering in its place: nothing is sent to it."""
    seen = hashlib.sha256(der).hexdigest()
    known = read_file(CERT)
    if pairing or not known:
        private_file(CERT, seen + '\n')
        return
    if seen != known:
        raise CertificateChanged(
            'the TV\'s certificate changed (SHA-256 %s..., kept %s...), so nothing was sent to it. If the TV was reset or '
            'replaced, pair again: %s (and choose Allow on the TV). If not, something else may be answering at its '
            'address.' % (seen[:16], known[:16], REPAIR))


def remote(ip, pairing=False):
    """The TV's remote control channel. Its token goes out only to the certificate kept (check_certificate); pair
    asks the TV afresh, without the old token, and keeps the certificate it finds."""
    import websocket   # pip install websocket-client
    url = 'wss://%s:8002/api/v2/channels/samsung.remote.control?name=%s' % (ip, NAME)
    token = '' if pairing else read_file(TOKEN)
    if token:
        url += '&token=' + token
    # The TV's own certificate is self-signed: it can't be checked against an authority (CERT_NONE), only against the
    # one kept, before the token is sent (the token is part of the address).
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    sock = context.wrap_socket(socket.create_connection((ip, 8002), timeout=40), server_hostname=ip)
    try:
        check_certificate(sock.getpeercert(binary_form=True) or b'', pairing)
        ws = websocket.create_connection(url, timeout=40, socket=sock)
    except Exception:
        sock.close()
        raise
    hello = json.loads(ws.recv())
    if hello.get('event') != 'ms.channel.connect':
        ws.close()
        raise ConnectionError('the TV said %s (choose Allow on the TV, then try again)' % hello.get('event'))
    token = hello.get('data', {}).get('token')
    if token:
        private_file(TOKEN, token)
    return ws


def key(ws, name):
    ws.send(json.dumps({'method': 'ms.remote.control', 'params': {
        'Cmd': 'Click', 'DataOfCmd': name, 'Option': 'false', 'TypeOfRemote': 'SendRemoteKey'}}))
    time.sleep(0.4)


def power_key(ip):
    ws = remote(ip)
    key(ws, 'KEY_POWER')
    ws.close()


def wake_on_lan(ip, mac):
    """Needs the TV's Power On with Mobile (Settings, General, Network, Expert Settings)."""
    if not mac:
        return
    packet = b'\xff' * 6 + bytes.fromhex(mac.replace(':', '').replace('-', '')) * 16
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    try:   # from the adapter that reaches the TV (Windows may pick another for a broadcast)
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.connect((ip, 9))
        s.bind((probe.getsockname()[0], 0))
        probe.close()
    except OSError:
        pass
    for addr in ('255.255.255.255', ip.rsplit('.', 1)[0] + '.255'):
        for port in (9, 7):
            try:
                s.sendto(packet, (addr, port))
            except OSError:
                pass
    s.close()


def set_volume(ip, volume):
    body = ('<?xml version="1.0"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
            's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body>'
            '<u:SetVolume xmlns:u="urn:schemas-upnp-org:service:RenderingControl:1"><InstanceID>0</InstanceID>'
            '<Channel>Master</Channel><DesiredVolume>%d</DesiredVolume></u:SetVolume></s:Body></s:Envelope>' % volume)
    req = urllib.request.Request('http://%s:9197/upnp/control/RenderingControl1' % ip, body.encode(), {
        'Content-Type': 'text/xml; charset="utf-8"',
        'SOAPAction': '"urn:schemas-upnp-org:service:RenderingControl:1#SetVolume"'})
    urllib.request.urlopen(req, timeout=6).read()


def open_hushscreen(ip):
    """Over SDB (Developer Mode), as tizen/install.py does: the remote channel's launch doesn't bring it to the front."""
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'tizen'))
    from install import Sdb

    def sdb():
        for _ in range(5):   # the TV refuses a second connection for a few seconds
            try:
                return Sdb(ip)
            except (OSError, ConnectionError):
                time.sleep(3)
        return Sdb(ip)

    # Running behind Smart Hub it's "resumed" (Hushscreen then brings itself to the front); not running, "launched".
    out = sdb().shell('0 was_execute ' + HUSHSCREEN, r'launched|resumed|spend time', 20)
    if 'launched' not in out and 'resumed' not in out:
        raise ConnectionError('the TV said: ' + ' '.join(out.split()))


def open_youtube(ip, link):
    """The TV's DIAL server opens YouTube at a video: v=<id> (and list=<id> for a playlist)."""
    from urllib.parse import urlparse, parse_qs
    u = urlparse(link)
    q = parse_qs(u.query)
    params = {}
    if 'v' in q:
        params['v'] = q['v'][0]
    elif u.netloc.endswith('youtu.be'):
        params['v'] = u.path.strip('/')
    elif '/live/' in u.path or '/shorts/' in u.path:
        params['v'] = u.path.rstrip('/').split('/')[-1]
    if 'list' in q:
        params['list'] = q['list'][0]
    body = '&'.join('%s=%s' % kv for kv in params.items()).encode()
    req = urllib.request.Request('http://%s:8080/ws/apps/YouTube' % ip, body,
                                 {'Content-Type': 'text/plain; charset="utf-8"'}, method='POST')
    urllib.request.urlopen(req, timeout=10).read()


def wait_for(ip, want, seconds):
    end = time.time() + seconds
    while time.time() < end:
        if power_state(ip) == want:
            return True
        time.sleep(2)
    return False


def turn_on(ip, mac):
    if power_state(ip) == 'on':
        return True
    for _ in range(3):
        wake_on_lan(ip, mac)
        if wait_for(ip, 'on', 20):
            return True
        if power_state(ip) == 'standby':   # the network still answers: the power key wakes it
            try:
                power_key(ip)
            except Exception as e:
                log('power key: %s' % e)
            if wait_for(ip, 'on', 20):
                return True
    return False


class Watch:
    """When the TV comes on, from its power readings one a second: 'on', 'standby', or None (no answer).

    Off is two 'standby' readings, or many readings without an answer (a TV whose server sleeps in standby): a couple
    of missed answers (Wi-Fi, the computer busy or waking) are not the TV going off, or Hushscreen would be opened over
    whatever plays when they end. After the computer's clock jumps (it slept, or its time was set), what the TV did
    meanwhile is unknown: missed answers while the network comes back don't count, and the next answer is only where
    things stand, not a change."""
    NONES = 6

    def __init__(self):
        self.state, self.away, self.standbys, self.quiet = None, 0, 0, False

    def jumped(self):
        self.state, self.away, self.standbys, self.quiet = None, 0, 0, True

    def reading(self, now):
        """True when this reading is the TV coming on."""
        if now == 'on':
            came_on = self.state == 'off'
            self.state, self.away, self.standbys, self.quiet = 'on', 0, 0, False
            return came_on
        if now == 'standby':
            self.standbys += 1
            self.quiet = False
        if not self.quiet:
            self.away += 1
        if self.standbys >= 2 or self.away >= self.NONES:
            self.state = 'off'
        return False


def clock_jumped(before, after):
    """Between two (time.time(), time.monotonic()) readings a second or a few apart: the wall clock moved unlike the
    monotonic one (the computer slept, or its time was set), or a minute went by (a monotonic clock that counts sleep)."""
    wall, mono = after[0] - before[0], after[1] - before[1]
    return mono > 60 or abs(wall - mono) > 30


def watch(ip):
    w, last = Watch(), None
    while True:
        now = power_state(ip)
        stamp = (time.time(), time.monotonic())
        if last and clock_jumped(last, stamp):
            log("watch: the clock jumped (the computer slept?): waiting for the TV's next answer")
            w.jumped()
        if w.reading(now):
            # Smart Hub comes up a few seconds after the screen does: Hushscreen is started after it. Hushscreen itself
            # comes to the front only over Smart Hub, never over an app already playing (reopened() in web/home.js).
            for _ in range(3):
                try:
                    open_hushscreen(ip)
                    log('watch: TV came on, started Hushscreen')
                    break
                except Exception as e:
                    log('watch: %s' % e)
                    time.sleep(4)
        last = (time.time(), time.monotonic())   # after opening, whose own time is no jump
        time.sleep(1)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'status'
    s = settings()
    ip = s['ip']
    move_old_token()
    try:
        run(cmd, s, ip)
    except CertificateChanged as e:
        log('%s: %s' % (cmd, e))
        sys.exit(1)


def run(cmd, s, ip):
    if cmd == 'status':
        print('TV:', power_state(ip) or 'not answering')
    elif cmd == 'pair':
        print('Look at the TV and choose Allow ...')
        remote(ip, pairing=True).close()
        print("Paired (the token and the TV's certificate are kept in %s)." % DATA if os.path.exists(TOKEN)
              else 'Connected.')
    elif cmd == 'off':
        if power_state(ip) != 'on':   # KEY_POWER toggles: a TV that is off would come on
            log('off: TV already off')
            return
        power_key(ip)
        log('off: done' if wait_for(ip, 'standby', 20) or power_state(ip) is None else 'off: TV still on')
    elif cmd == 'morning':
        if power_state(ip) == 'on':   # someone is already watching: no volume, nothing opened over it
            log('morning: the TV is already on, left as it is')
            return
        if not turn_on(ip, s['mac']):
            log('morning: the TV did not come on')
            sys.exit(1)
        time.sleep(20)   # let the TV finish starting (and the watcher open Hushscreen first)
        try:
            set_volume(ip, s['volume'])
        except Exception as e:
            log('volume: %s' % e)
        try:
            if s['youtube']:
                open_youtube(ip, s['youtube'])
            else:
                open_hushscreen(ip)
        except Exception as e:
            log('open: %s' % e)
        try:
            time.sleep(4)
            set_volume(ip, s['volume'])   # some apps set their own volume as they open
        except Exception:
            pass
        log('morning: on, volume %d%s' % (s['volume'], ', YouTube' if s['youtube'] else ''))
    elif cmd == 'watch':
        watch(ip)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
