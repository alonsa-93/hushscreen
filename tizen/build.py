#!/usr/bin/env python3
"""Builds Hushscreen for Samsung TVs (Tizen): Hushscreen-tizen.wgt, the package the TV installs.

    python tizen/build.py                 # Hushscreen-tizen.wgt, not signed yet
    python tizen/build.py --sign PROFILE  # signed with a certificate profile of Samsung's Tizen tools
    python tizen/build.py --preview       # also leaves the files in out/tizen/ to open index.html in a browser
    python tizen/build.py --config other.properties
    python tizen/build.py --generic       # without config.properties: the TV's time zone picks the city

TVs only install signed packages: --sign runs `tizen package` (Tizen Studio's command line) with a profile made there.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.dom.minidom
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import webapp  # noqa: E402

OUT = os.path.join(ROOT, 'out', 'tizen')
WGT = os.path.join(ROOT, 'Hushscreen-tizen.wgt')


def tizen_cli():
    """Samsung's `tizen` command (Tizen Studio or the Tizen SDK), or None."""
    name = 'tizen.bat' if os.name == 'nt' else 'tizen'
    home = os.path.expanduser('~')
    for base in (os.environ.get('TIZEN_STUDIO', ''), os.path.join(home, 'tizen-studio'),
                 os.path.join(home, 'tizen-sdk'), 'C:\\tizen-studio'):
        path = os.path.join(base, 'tools', 'ide', 'bin', name)
        if base and os.path.exists(path):
            return path
    return shutil.which('tizen')


def sign(profile):
    cli = tizen_cli()
    if not cli:
        sys.exit('Signing needs Samsung\'s Tizen tools (Tizen Studio). Not found: set TIZEN_STUDIO to where they are.')
    # In a folder of its own: Samsung's tools stumble on paths outside plain ASCII.
    work = tempfile.mkdtemp()
    try:
        unsigned, out = os.path.join(work, 'Hushscreen-tizen.wgt'), os.path.join(work, 'signed')
        os.mkdir(out)
        shutil.copy(WGT, unsigned)
        run = subprocess.run([cli, 'package', '-t', 'wgt', '-s', profile, '-o', out, '--', unsigned],
                             capture_output=True, text=True)
        made = [n for n in os.listdir(out) if n.endswith('.wgt')]
        if run.returncode != 0 or not made:
            sys.exit('`tizen package` didn\'t sign it:\n' + (run.stdout + run.stderr).strip())
        shutil.move(os.path.join(out, made[0]), WGT)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    with zipfile.ZipFile(WGT) as z:
        names = z.namelist()
    if 'author-signature.xml' not in names or 'signature1.xml' not in names:
        sys.exit('The package came back without its signatures.')


# What the page needs to come to the front by itself (the Home button, bedtime, the start guard) and to see the TV
# come on in standby (morning_volume): it keeps running behind other apps and in standby (background-support), and
# coming back doesn't load it again (reload="disable").
FRONT = '''    <tizen:app-control>
        <tizen:src name="index.html" reload="disable"/>
        <tizen:operation name="http://tizen.org/appcontrol/operation/default"/>
    </tizen:app-control>
'''


def manifest_for(config):
    """tizen/config.xml, with what coming to the front needs when a setting asks for it."""
    with open(os.path.join(ROOT, 'tizen', 'config.xml'), encoding='utf-8') as f:
        manifest = f.read()
    # The same settings as home.js's loop that watches the TV's power (bedtime, the Home button, the morning volume).
    if config.get('homeButton') or config.get('bedtime') or config.get('morningVolume', -1) >= 0:
        profile, off = '    <tizen:profile name="tv-samsung"/>\n', 'background-support="disable"'
        if manifest.count(profile) != 1 or manifest.count(off) != 1:
            sys.exit('tizen/config.xml changed: tizen/build.py no longer finds where its lines go.')
        manifest = manifest.replace(profile, FRONT + profile).replace(off, 'background-support="enable"')
    xml.dom.minidom.parseString(manifest.encode('utf-8'))   # a manifest that isn't XML only fails on the TV
    return manifest


def build(preview, config, profile):
    manifest = manifest_for(config)
    app_id = re.search(r'<tizen:application id="([^"]+)"', manifest).group(1)
    version = re.search(r'<widget [^>]*version="([^"]+)"', manifest).group(1)
    app = webapp.files(config, 'tizen/build.py')
    app['config.xml'] = manifest.encode('utf-8')
    with open(os.path.join(ROOT, 'tizen', 'icon.png'), 'rb') as f:
        app['icon.png'] = f.read()

    with zipfile.ZipFile(WGT, 'w', zipfile.ZIP_DEFLATED) as z:
        for path in sorted(app):
            z.writestr(path, app[path])
    if profile:
        sign(profile)

    if preview:
        webapp.preview(app, OUT)
        print('Preview: open out/tizen/index.html in a browser.')
    print('Built %s (%s %s, %d KB, %s)' % (os.path.basename(WGT), app_id, version, os.path.getsize(WGT) // 1024,
                                           'signed with "%s"' % profile if profile else 'not signed'))
    if not config['tmdbKey']:
        print('No TMDB key built in: the picks come once one is typed on the TV (Home Settings > TMDB key).')


if __name__ == '__main__':
    args = sys.argv[1:]
    profile = args[args.index('--sign') + 1] if '--sign' in args else None
    build('--preview' in args, webapp.config_from_args(args), profile)
