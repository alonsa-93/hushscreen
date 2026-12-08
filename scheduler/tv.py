"""The Samsung TV from a computer at home: Framely in front whenever the TV comes on, and a morning start.

    python scheduler/tv.py pair        once: the TV asks to allow this computer (choose Allow on the TV)
    python scheduler/tv.py watch       runs all the time: whenever the TV comes on, it opens Framely
    python scheduler/tv.py morning     turns the TV on, sets the volume, opens a YouTube link (or Framely)
    python scheduler/tv.py off         turns the TV off (Framely's own bedtime does this without a computer)
    python scheduler/tv.py status      prints what the TV says

Settings are in tv.ini beside this file (copy tv.example.ini). The pairing token is kept in token.txt beside it.
Both stay on this computer (.gitignore). Needs Python 3 and, for pair, morning and off, `pip install websocket-client`.
"""
import base64, configparser, json, os, socket, ssl, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
INI = os.path.join(HERE, 'tv.ini')
TOKEN = os.path.join(HERE, 'token.txt')
LOG = os.path.join(HERE, 'tv.log')
NAME = base64.b64encode(b'Framely PC').decode()
FRAMELY = 'FramelyApp.Framely'


def settings():
    c = configparser.ConfigParser()
    c.read(INI, encoding='utf-8')
    s = c['tv'] if 'tv' in c else {}
    if not s.get('ip'):
        sys.exit('Set the TV\'s address in %s (copy tv.example.ini).' % INI)
    return {'ip': s.get('ip').strip(), 'mac': s.get('mac', '').strip(), 'volume': int(s.get('volume', '15')),
            'youtube': s.get('youtube', '').strip()}


def log(text):
    line = time.strftime('%Y-%m-%d %H:%M:%S ') + text
    print(line)
    try:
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


def remote(ip):
    import websocket   # pip install websocket-client
    url = 'wss://%s:8002/api/v2/channels/samsung.remote.control?name=%s' % (ip, NAME)
    if os.path.exists(TOKEN):
        with open(TOKEN) as f:
            url += '&token=' + f.read().strip()
    # The TV's own certificate is self-signed: on the home network, its address is what's checked.
    ws = websocket.create_connection(url, timeout=40, sslopt={'cert_reqs': ssl.CERT_NONE, 'check_hostname': False})
    hello = json.loads(ws.recv())
    if hello.get('event') != 'ms.channel.connect':
        ws.close()
        raise ConnectionError('the TV said %s (choose Allow on the TV, then try again)' % hello.get('event'))
    token = hello.get('data', {}).get('token')
    if token:
        with open(TOKEN, 'w') as f:
            f.write(token)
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


def open_framely(ip):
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

    # Running behind Smart Hub it's "resumed" (Framely then brings itself to the front); not running, "launched".
    out = sdb().shell('0 was_execute ' + FRAMELY, r'launched|resumed|spend time', 20)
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


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'status'
    s = settings()
    ip = s['ip']
    if cmd == 'status':
        print('TV:', power_state(ip) or 'not answering')
    elif cmd == 'pair':
        print('Look at the TV and choose Allow ...')
        remote(ip).close()
        print('Paired.' if os.path.exists(TOKEN) else 'Connected.')
    elif cmd == 'off':
        if power_state(ip) != 'on':   # KEY_POWER toggles: a TV that is off would come on
            log('off: TV already off')
            return
        power_key(ip)
        log('off: done' if wait_for(ip, 'standby', 20) or power_state(ip) is None else 'off: TV still on')
    elif cmd == 'morning':
        if not turn_on(ip, s['mac']):
            log('morning: the TV did not come on')
            sys.exit(1)
        time.sleep(20)   # let the TV finish starting (and the watcher open Framely first)
        try:
            set_volume(ip, s['volume'])
        except Exception as e:
            log('volume: %s' % e)
        try:
            if s['youtube']:
                open_youtube(ip, s['youtube'])
            else:
                open_framely(ip)
        except Exception as e:
            log('open: %s' % e)
        try:
            time.sleep(4)
            set_volume(ip, s['volume'])   # some apps set their own volume as they open
        except Exception:
            pass
        log('morning: on, volume %d%s' % (s['volume'], ', YouTube' if s['youtube'] else ''))
    elif cmd == 'watch':
        # The TV coming on is a change to 'on' from off ('standby', or no answer) seen at least twice in a row, so a
        # single missed answer while it's on isn't taken for one.
        away, was_on = 0, power_state(ip) == 'on'
        while True:
            now = power_state(ip)
            if now == 'on':
                if not was_on and away >= 2:
                    # Smart Hub comes up a few seconds after the screen does: Framely is started after it.
                    for _ in range(3):
                        try:
                            open_framely(ip)
                            log('watch: TV came on, started Framely')
                            break
                        except Exception as e:
                            log('watch: %s' % e)
                            time.sleep(4)
                was_on, away = True, 0
            else:
                away += 1
                if away >= 2:
                    was_on = False
            time.sleep(1)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
