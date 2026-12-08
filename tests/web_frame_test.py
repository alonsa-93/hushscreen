#!/usr/bin/env python3
"""The photo frame's TV behaviour in a real browser (headless Chrome or Edge): bedtime and the TV turning off, Smart
Hub over Hushscreen, the remote's app buttons, the TV coming on. The page runs on the stand-in TV of tests/frame/.

    python tests/web_frame_test.py                  # every scenario
    python tests/web_frame_test.py hdmi-cec wake    # only these
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import webapp  # noqa: E402

SCENARIOS = ['start-guard', 'home-press', 'netflix-button', 'app-at-start', 'server-silent', 'stubborn', 'bedtime',
             'bedtime-tv-off', 'midnight', 'wake', 'flaky', 'hdmi-cec', 'hdmi-at-start', 'stall-hdmi', 'hub-slow-server',
             'home-view', 'netflix-at-boot', 'late-start', 'standby-silent', 'stall-netflix', 'gap-wake', 'reopen-over-app',
             'reopen-over-hub', 'today-weather']
BROWSERS = [os.environ.get('BROWSER', ''), r'C:\Program Files\Google\Chrome\Application\chrome.exe',
            r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', '/usr/bin/google-chrome', '/usr/bin/chromium',
            '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']


def browser():
    for b in BROWSERS:
        if b and os.path.exists(b):
            return b
    sys.exit('No Chrome or Edge found: set BROWSER to one.')


def main():
    work = tempfile.mkdtemp(prefix='hushscreen-test-')
    try:
        site = os.path.join(work, 'site')
        app = webapp.files(dict(webapp.GENERIC, wallpaperFile=[]), 'tests/web_frame_test.py')
        webapp.preview(app, site)
        for name in ('standin.js', 'scenarios.js'):
            shutil.copy(os.path.join(ROOT, 'tests', 'frame', name), os.path.join(site, name))
        page = os.path.join(site, 'index.html')
        with open(page, encoding='utf-8') as f:
            html = f.read()
        html = html.replace('<script src="$WEBAPIS/webapis/webapis.js"></script>', '')
        html = html.replace('<script src="config.js"></script>', '<script src="config.js"></script>\n<script src="standin.js"></script>')
        html = html.replace('<script src="home.js"></script>', '<script src="home.js"></script>\n<script src="scenarios.js"></script>')
        if 'standin.js' not in html or 'scenarios.js' not in html:
            sys.exit('web/index.html changed: the test no longer finds where its scripts go.')
        with open(page, 'w', encoding='utf-8') as f:
            f.write(html)
        url = 'file:///' + page.replace('\\', '/').lstrip('/')
        failed = 0
        names = sys.argv[1:] or SCENARIOS
        for name in names:
            profile = os.path.join(work, 'profile-' + name)
            run = subprocess.run([browser(), '--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check',
                                  '--allow-file-access-from-files', '--user-data-dir=' + profile, '--virtual-time-budget=5000',
                                  '--dump-dom', url + '?scenario=' + name], capture_output=True, timeout=120)
            dom = run.stdout.decode('utf-8', 'replace')
            m = re.search(r'<pre id="results">([\s\S]*?)</pre>', dom)
            text = (m.group(1) if m else '[%s]\nFAIL no results (the page never finished)\nRESULT: FAIL\n' % name)
            text = text.replace('&gt;', '>').replace('&lt;', '<').replace('&quot;', '"').replace('&#39;', "'").replace('&amp;', '&')
            print(text.rstrip())
            if 'RESULT: PASS' not in text:
                failed += 1
        print('\nweb_frame_test: %s' % ('all %d scenarios passed.' % len(names) if not failed else '%d of %d failed.' % (failed, len(names))))
        sys.exit(1 if failed else 0)
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    main()
