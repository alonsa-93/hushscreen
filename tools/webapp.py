"""The web app's files and settings, for tizen/build.py.

The settings come from config.properties (a copy of config.example.properties). --generic leaves it out: no keys, and
the TV's time zone picks the city, the currency and the region.
"""
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, 'assets')

GENERIC = {'tmdbKey': '', 'tmdbRegion': '', 'latitude': '', 'longitude': '', 'city': '', 'language': 'auto',
           'currency': '', 'temperature': 'auto', 'theme': 'auto', 'showCrypto': True, 'hideAnimation': False,
           'kidsPicks': False, 'hideApps': [], 'shelfApps': [], 'drawerFirst': False, 'smartHub': False,
           'openPicksIn': 'apps', 'clockFormat': 'auto'}


def config_from_args(args):
    """The settings for these command-line arguments (--generic, --config PATH or config.properties)."""
    if '--generic' in args:
        return dict(GENERIC)
    path = os.path.join(ROOT, 'config.properties')
    if '--config' in args:
        path = os.path.abspath(args[args.index('--config') + 1])
    return read_config(path)


def read_config(path):
    if not os.path.exists(path):
        shutil.copy(os.path.join(ROOT, 'config.example.properties'), path)
        print('Created config.properties: fill in your city and your choices there, then build again.')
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

    return {
        'tmdbKey': values.get('tmdb_key', ''),
        'tmdbRegion': values.get('tmdb_region', 'US') or 'US',
        'latitude': number('latitude', '40.7128'),
        'longitude': number('longitude', '-74.0060'),
        'city': values.get('city', ''),
        'language': values.get('language', 'auto') or 'auto',
        'currency': values.get('currency', 'USD') or 'USD',
        'temperature': values.get('temperature', 'auto') or 'auto',
        'theme': values.get('theme', 'auto') or 'auto',
        'showCrypto': values.get('show_crypto', 'true').lower() != 'false',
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
        # Home pressed in an app opened from here, or Smart Hub coming up over Framely, brings Framely back. It changes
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
        'morningVolume': whole('morning_volume', '-1'),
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
            out[name] = f.read()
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
    out['config.js'] = ('/* Generated by %s. */\nwindow.CONFIG = %s;\n'
                        % (made_by, json.dumps(config, ensure_ascii=False))).encode('utf-8')
    out['coins.js'] = ('window.COINS = %s;\n' % json.dumps(coins())).encode('utf-8')
    out['i18n.js'] = ('/* Generated by %s from assets/i18n. */\nwindow.I18N_CATALOGUES = %s;\n'
                      % (made_by, json.dumps(catalogues(), ensure_ascii=False, separators=(',', ':')))).encode('utf-8')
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
