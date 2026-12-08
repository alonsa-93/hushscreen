"""The web app's files and settings, for tizen/build.py.

The settings come from config.properties (a copy of config.example.properties). --generic leaves it out: no keys, and
the TV's time zone picks the city, the currency and the region. Photos (wallpaper=) go in without their EXIF, XMP and
other metadata (camera, date, GPS position): see jpeg_without_metadata.
"""
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, 'assets')

GENERIC = {'tmdbKey': '', 'tmdbRegion': '', 'latitude': '', 'longitude': '', 'city': '', 'language': 'auto',
           'currency': '', 'temperature': 'auto', 'theme': 'auto', 'showCrypto': False, 'hideAnimation': False,
           'kidsPicks': False, 'hideApps': [], 'shelfApps': [], 'drawerFirst': False, 'smartHub': False,
           'openPicksIn': 'apps', 'clockFormat': 'auto'}


def config_from_args(args):
    """The settings for these command-line arguments (--generic, --config PATH or config.properties)."""
    if '--generic' in args:
        return dict(GENERIC)
    if '--config' in args:
        at = args.index('--config') + 1
        if at >= len(args):
            sys.exit('--config needs a file: --config other.properties')
        path = os.path.abspath(args[at])
        if not os.path.isfile(path):
            sys.exit('%s not found.' % path)
        return read_config(path)
    path = os.path.join(ROOT, 'config.properties')
    if not os.path.exists(path):
        # The first build: the example's city and choices would only be a stranger's, so it stops here.
        shutil.copy(os.path.join(ROOT, 'config.example.properties'), path)
        sys.exit('Created config.properties from config.example.properties: fill in your city and your choices '
                 'there, then build again.')
    return read_config(path)


def read_config(path):
    values = {}
    try:
        with open(path, encoding='utf-8-sig') as f:
            lines = f.readlines()
    except UnicodeDecodeError:   # Notepad's "Unicode" is UTF-16
        sys.exit('config.properties is saved as UTF-16 (Notepad\'s "Unicode"). Save it as UTF-8 and build again.')
    for line in lines:
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        values[key.strip()] = value.strip().strip('"')

    def number(key, default):
        v = values.get(key, '') or default
        if not re.match(r'^-?\d+(\.\d+)?$', v):
            sys.exit('config.properties: %s must be a number (got "%s")' % (key, v))
        return v

    def whole(key, default):
        v = number(key, default)
        if '.' in v:
            sys.exit('config.properties: %s must be a whole number (got "%s")' % (key, v))
        return int(v)

    def flag(key, default):
        return values.get(key, default).strip().lower() == 'true'

    def items(key):
        return [s.strip() for s in values.get(key, '').split(',') if s.strip()]

    bedtime = values.get('bedtime', '').strip()
    m = re.match(r'^(\d{1,2}):(\d{2})$', bedtime)
    if bedtime and not (m and int(m.group(1)) < 24 and int(m.group(2)) < 60):
        sys.exit('config.properties: bedtime must be a time such as 21:30 (got "%s")' % bedtime)
    hours = values.get('morning_hours', '').strip() or '5-10'
    m = re.match(r'^(\d{1,2})-(\d{1,2})$', hours)
    if not (m and int(m.group(1)) < int(m.group(2)) <= 24):
        sys.exit('config.properties: morning_hours must be two hours such as 5-10 (got "%s")' % hours)
    clock = values.get('clock_format', '').strip()

    def within(key, default, low, high):
        v = number(key, default)
        if not low <= float(v) <= high:
            sys.exit('config.properties: %s must be between %s and %s (got "%s")' % (key, low, high, v))
        return v

    volume = whole('morning_volume', '-1')
    if volume != -1 and not 0 <= volume <= 100:
        sys.exit('config.properties: morning_volume must be -1 (unchanged) or 0 to 100 (got "%s")' % volume)

    return {
        'tmdbKey': values.get('tmdb_key', ''),
        'tmdbRegion': values.get('tmdb_region', 'US') or 'US',
        'latitude': within('latitude', '40.7128', -90, 90),
        'longitude': within('longitude', '-74.0060', -180, 180),
        'city': values.get('city', ''),
        'language': values.get('language', 'auto') or 'auto',
        'currency': values.get('currency', 'USD') or 'USD',
        'temperature': values.get('temperature', 'auto') or 'auto',
        'theme': values.get('theme', 'auto') or 'auto',
        # Off unless asked for: the drawer then asks Binance for prices from the home network.
        'showCrypto': flag('show_crypto', 'false'),
        'hideAnimation': flag('hide_animation', 'false'),
        # Picks only rated L or 10 in Brazil, without horror, thriller or crime. Not in Home Settings: kids can't undo it.
        'kidsPicks': flag('kids_picks', 'false'),
        'hideApps': items('hide_apps'),
        # Where Home Settings' Picks from switches start: netflix, prime, disney...
        'hideServices': [s.lower() for s in items('hide_services')],
        # A pick opens its title's page in its app, where the TV's app takes one (Watchmode's free plan).
        'watchmodeKey': values.get('watchmode_key', '').strip(),
        'shelfApps': items('shelf_apps'),
        'drawerFirst': flag('drawer_first', 'false'),
        # Home pressed in an app opened from here, or Smart Hub coming up over Hushscreen, brings Hushscreen back. It changes
        # the package's manifest (tizen/build.py).
        'homeButton': flag('samsung_home_button', 'false'),
        # A Smart Hub button in the drawer.
        'smartHub': flag('samsung_hub_shortcut', 'false'),
        'openPicksIn': 'apps',
        # 24 or 12 forces the clock; auto follows the language's catalogue.
        'clockFormat': clock if clock in ('24', '12') else 'auto',
        # Optional: an RPDB key (ratingposterdb.com): posters with their ratings.
        'rpdbKey': values.get('rpdb_key', '').strip(),
        # Trakt (Home Settings > Trakt): only the Client ID of the person's own API app; no secret (device code with PKCE).
        'traktClientId': values.get('trakt_client_id', '').strip(),
        # Photos on this computer (one .jpg, or a folder of them), packed as wallpapers/NN.jpg and shown behind the home
        # screen. Their paths never go into the app.
        'wallpaperFile': wallpaper_file(values.get('wallpaper', '').strip()),
        # With a folder of photos: how long each one shows before the next (seconds).
        'wallpaperSeconds': whole('wallpaper_seconds', '10'),
        # A label ("היום בתל אביב") turns on a line under the date with today's weather, in Hebrew.
        'todayWeather': values.get('today_weather', '').strip(),
        # HH:MM every day: a full-screen goodnight message over any app, and bedtime_off_seconds later the TV turns off.
        'bedtime': bedtime,
        'bedtimeText': values.get('bedtime_text', '').strip() or 'זה הזמן ללכת לישון',
        'bedtimeHint': values.get('bedtime_hint', '').strip() or 'לחיצה על כפתור כלשהו בשלט סוגרת את ההודעה',
        'bedtimeOff': whole('bedtime_off_seconds', '-1'),
        # The first time the TV comes on in morning_hours, its volume goes to morning_volume.
        'morningVolume': volume,
        'morningHours': hours,
    }


def wallpaper_file(path):
    """The photos: one .jpg, or every .jpg in a folder (in name order). [] when unset."""
    if not path:
        return []
    path = os.path.join(ROOT, os.path.expanduser(path))
    if os.path.isdir(path):
        found = [os.path.join(path, n) for n in sorted(os.listdir(path)) if n.lower().endswith(('.jpg', '.jpeg'))]
        if not found:
            sys.exit('config.properties: no .jpg in the wallpaper folder %s' % path)
        return found
    if not os.path.isfile(path):
        sys.exit('config.properties: wallpaper %s not found' % path)
    if not path.lower().endswith(('.jpg', '.jpeg')):
        sys.exit('config.properties: wallpaper must be a .jpg or a folder of them (got %s)' % path)
    return [path]


# JPEG segments kept: the picture itself, JFIF (APP0), the color profile (APP2 ICC_PROFILE) and Adobe's color transform
# (APP14). The rest of APP1 to APP15 goes (EXIF and XMP: camera, date, GPS position; IPTC; makers' notes), with
# comments (COM) and whatever follows the picture's end (a phone's second image: a depth map, an HDR layer, with
# their own EXIF). Only the EXIF orientation is carried over, in a new EXIF of its own, so a portrait photo still
# stands upright. Nothing is decoded or compressed again: the picture's bytes stay as they were.
def jpeg_without_metadata(data, name):
    """The photo's bytes without its metadata; stops the build for a file that isn't a JPEG it can read."""
    def bad(why):
        sys.exit('config.properties: wallpaper %s %s, so its camera and location data can\'t be taken out: it isn\'t '
                 'built in. Save it again as a JPEG (tools/tv_photos.py does).' % (name, why))

    if data[:2] != b'\xff\xd8':
        bad('is not a JPEG')
    out, orientation, i, n = [b'\xff\xd8'], 1, 2, len(data)
    while True:
        if i >= n or data[i] != 0xFF:
            bad('is damaged')
        while i < n and data[i] == 0xFF:   # fill bytes before a marker
            i += 1
        if i >= n:
            bad('is cut short')
        marker = data[i]
        i += 1
        if marker == 0xD9:   # the end of the picture: anything after it goes
            out.append(b'\xff\xd9')
            break
        if 0xD0 <= marker <= 0xD7 or marker == 0x01:   # markers without a length
            out.append(bytes((0xFF, marker)))
            continue
        length = int.from_bytes(data[i:i + 2], 'big')
        if length < 2 or i + length > n:
            bad('is damaged')
        body = data[i + 2:i + length]
        segment = bytes((0xFF, marker)) + data[i:i + length]
        i += length
        if marker == 0xE1 and body[:6] == b'Exif\0\0':
            orientation = exif_orientation(body[6:])
        app = 0xE0 <= marker <= 0xEF or marker == 0xFE
        if not app or marker in (0xE0, 0xEE) or (marker == 0xE2 and body[:12] == b'ICC_PROFILE\0'):
            out.append(segment)
        if marker == 0xDA:   # a scan: its coded data runs to the next marker (0xFF 0x00 and RSTn are inside it)
            j = i
            while True:
                j = data.find(b'\xff', j)
                if j < 0 or j + 1 >= n:
                    bad('is cut short')
                if data[j + 1] == 0x00 or 0xD0 <= data[j + 1] <= 0xD7:
                    j += 2
                    continue
                break
            out.append(data[i:j])
            i = j
    if orientation != 1:
        # After JFIF when there is one (it has to come first), else right after the start.
        at = 2 if len(out) > 1 and out[1][:2] == b'\xff\xe0' else 1
        out.insert(at, exif_with_orientation(orientation))
    return b''.join(out)


def exif_orientation(tiff):
    """The Orientation tag (1 to 8) of an EXIF block's first IFD, 1 when there is none."""
    order = {b'II': 'little', b'MM': 'big'}.get(tiff[:2])
    if not order or len(tiff) < 8:
        return 1
    ifd = int.from_bytes(tiff[4:8], order)
    if ifd + 2 > len(tiff):
        return 1
    for k in range(int.from_bytes(tiff[ifd:ifd + 2], order)):
        e = ifd + 2 + 12 * k
        if e + 12 > len(tiff):
            break
        if int.from_bytes(tiff[e:e + 2], order) == 0x0112 and int.from_bytes(tiff[e + 2:e + 4], order) == 3:
            v = int.from_bytes(tiff[e + 8:e + 10], order)
            return v if 1 <= v <= 8 else 1
    return 1


def exif_with_orientation(orientation):
    """An APP1 EXIF segment holding nothing but the Orientation tag."""
    tiff = (b'MM\x00\x2a' + (8).to_bytes(4, 'big') + (1).to_bytes(2, 'big')
            + (0x0112).to_bytes(2, 'big') + (3).to_bytes(2, 'big') + (1).to_bytes(4, 'big')
            + orientation.to_bytes(2, 'big') + b'\0\0' + (0).to_bytes(4, 'big'))
    body = b'Exif\0\0' + tiff
    return b'\xff\xe1' + (len(body) + 2).to_bytes(2, 'big') + body


def js_json(value, **options):
    """JSON for a script: U+2028 and U+2029 are line breaks inside a JavaScript string before ES2019 (the TVs'
    Chromium), where JSON allows them raw, so they're written as escapes."""
    return json.dumps(value, ensure_ascii=False, **options).replace('\u2028', '\\u2028').replace('\u2029', '\\u2029')


def coins():
    """The coins' logos as SVG paths (BTC, ETH, SOL, USDT)."""
    with open(os.path.join(ASSETS, 'coins.json'), encoding='utf-8') as f:
        found = json.load(f)
    return [found[name] for name in ('btc', 'eth', 'sol', 'usdt')]


def catalogues():
    """Each language's catalogue (assets/i18n, English is the code's own text): {lang: {key: text}}."""
    out = {}
    folder = os.path.join(ASSETS, 'i18n')
    for name in sorted(os.listdir(folder)):
        if name.endswith('.json') and name != 'en.json':
            with open(os.path.join(folder, name), encoding='utf-8') as f:
                out[name[:-5]] = dict(sorted(json.load(f).items()))
    return out


def files(config, made_by):
    """The web app's files, {path inside the app: bytes}: web/, the settings, the catalogues, the symbols and fonts."""
    out = {}
    config = dict(config)
    shown = []
    for i, path in enumerate(config.pop('wallpaperFile', []) or []):
        name = 'wallpapers/%02d.jpg' % (i + 1)
        with open(path, 'rb') as f:
            out[name] = jpeg_without_metadata(f.read(), path)
        shown.append(name)
    if shown:
        config['wallpaper'] = shown[0]
        config['wallpapers'] = shown
    web = os.path.join(ROOT, 'web')
    for name in sorted(os.listdir(web)):
        if os.path.isdir(os.path.join(web, name)):
            continue
        with open(os.path.join(web, name), 'rb') as f:
            out[name] = f.read()
    icons = os.path.join(web, 'icons')
    for name in sorted(os.listdir(icons)):
        with open(os.path.join(icons, name), 'rb') as f:
            out['icons/' + name] = f.read()
    out['config.js'] = ('/* Generated by %s. */\nwindow.CONFIG = %s;\n' % (made_by, js_json(config))).encode('utf-8')
    out['coins.js'] = ('window.COINS = %s;\n' % json.dumps(coins())).encode('utf-8')
    out['i18n.js'] = ('/* Generated by %s from assets/i18n. */\nwindow.I18N_CATALOGUES = %s;\n'
                      % (made_by, js_json(catalogues(), separators=(',', ':')))).encode('utf-8')
    symbols = os.path.join(ASSETS, 'symbols')
    for name in sorted(os.listdir(symbols)):
        if name.endswith('.png') or name.startswith('LICENSE'):
            with open(os.path.join(symbols, name), 'rb') as f:
                out['symbols/' + name] = f.read()
    for name in ('InterVariable.ttf', 'OFL.txt'):
        with open(os.path.join(ASSETS, 'fonts', name), 'rb') as f:
            out['fonts/' + name] = f.read()
    # Inter in fixed weights for older Chromium (home.css's @font-face); the variable font above stays for the rest.
    fonts = os.path.join(web, 'fonts')
    for name in sorted(os.listdir(fonts)):
        if name.endswith('.woff2'):
            with open(os.path.join(fonts, name), 'rb') as f:
                out['fonts/' + name] = f.read()
    return out


def preview(app, out_dir):
    """Leaves the app's files in out_dir, to open index.html in a browser."""
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    for path, content in app.items():
        target = os.path.join(out_dir, path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, 'wb') as f:
            f.write(content)
