"""tools/webapp.py and tizen/build.py: config.properties' checks and defaults, what a first build does without one, the
photos' metadata taken out, config.js safe for older JavaScript, and when the package keeps running in standby.
Pillow, where it's installed, also checks a real photo; without it the hand-made JPEGs below still run.

    python -m unittest discover -s tests -p "test_*.py"
"""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import importlib.util
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import webapp  # noqa: E402

# tizen/build.py under a name of its own (another installed package may be called build).
_spec = importlib.util.spec_from_file_location('hushscreen_build', os.path.join(ROOT, 'tizen', 'build.py'))
build = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(build)

try:
    from PIL import Image
except ImportError:
    Image = None


class Folder(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix='hushscreen-webapp-')
        self.addCleanup(shutil.rmtree, self.dir, True)

    def config(self, text):
        """read_config over a config.properties holding this text."""
        path = os.path.join(self.dir, 'test.properties')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(text)
        return webapp.read_config(path)

    def refused(self, text):
        """The message a build stops with for this config.properties."""
        with self.assertRaises(SystemExit) as e:
            self.config(text)
        return str(e.exception.code)


class ValidationTest(Folder):
    def test_morning_volume(self):
        for good in ('-1', '0', '15', '100', ''):
            self.config('morning_volume=%s\n' % good)
        self.assertEqual(self.config('morning_volume=15\n')['morningVolume'], 15)
        self.assertEqual(self.config('')['morningVolume'], -1)
        for bad in ('101', '-2', '250'):
            self.assertIn('morning_volume must be -1 (unchanged) or 0 to 100', self.refused('morning_volume=%s\n' % bad))
        self.assertIn('whole number', self.refused('morning_volume=1.5\n'))

    def test_coordinates(self):
        c = self.config('latitude=-33.8688\nlongitude=151.2093\n')
        self.assertEqual((c['latitude'], c['longitude']), ('-33.8688', '151.2093'))
        self.config('latitude=90\nlongitude=-180\n')
        self.assertIn('latitude must be between -90 and 90', self.refused('latitude=91\n'))
        self.assertIn('latitude must be between -90 and 90', self.refused('latitude=-90.5\n'))
        self.assertIn('longitude must be between -180 and 180', self.refused('longitude=181\n'))
        self.assertIn('must be a number', self.refused('latitude=north\n'))

    def test_hash_inside_a_value_stays(self):
        c = self.config('bedtime_text=Lights out #1 # really\n# a comment line\nbedtime_hint=#\n')
        self.assertEqual(c['bedtimeText'], 'Lights out #1 # really')
        self.assertEqual(c['bedtimeHint'], '#')


class DefaultsTest(Folder):
    def test_crypto_prices_are_off_unless_asked(self):
        self.assertIs(webapp.GENERIC['showCrypto'], False)
        self.assertIs(self.config('')['showCrypto'], False)
        self.assertIs(self.config('show_crypto=\n')['showCrypto'], False)
        self.assertIs(self.config('show_crypto=yes please\n')['showCrypto'], False)
        self.assertIs(self.config('show_crypto=true\n')['showCrypto'], True)
        self.assertIs(self.config('show_crypto=TRUE\n')['showCrypto'], True)

    def test_the_example_keeps_them_off(self):
        with open(os.path.join(ROOT, 'config.example.properties'), encoding='utf-8') as f:
            self.assertIn('show_crypto=false', f.read().splitlines())


class FirstBuildTest(Folder):
    def setUp(self):
        super().setUp()
        shutil.copy(os.path.join(ROOT, 'config.example.properties'), self.dir)
        p = mock.patch.object(webapp, 'ROOT', self.dir)
        p.start()
        self.addCleanup(p.stop)

    def test_without_config_properties_it_creates_one_and_stops(self):
        with self.assertRaises(SystemExit) as e:
            webapp.config_from_args([])
        self.assertIn('Created config.properties', str(e.exception.code))
        made = os.path.join(self.dir, 'config.properties')
        with open(made, encoding='utf-8') as f, open(os.path.join(self.dir, 'config.example.properties'), encoding='utf-8') as g:
            self.assertEqual(f.read(), g.read())
        self.assertEqual(webapp.config_from_args([]), webapp.read_config(made), 'the next build reads it')

    def test_generic_needs_none(self):
        self.assertEqual(webapp.config_from_args(['--generic']), webapp.GENERIC)
        self.assertFalse(os.path.exists(os.path.join(self.dir, 'config.properties')))

    def test_config_path(self):
        other = os.path.join(self.dir, 'other.properties')
        with open(other, 'w', encoding='utf-8') as f:
            f.write('latitude=48.8566\nlongitude=2.3522\n')
        self.assertEqual(webapp.config_from_args(['--config', other])['latitude'], '48.8566')
        with self.assertRaises(SystemExit) as e:
            webapp.config_from_args(['--config', os.path.join(self.dir, 'missing.properties')])
        self.assertIn('not found', str(e.exception.code))
        self.assertFalse(os.path.exists(os.path.join(self.dir, 'missing.properties')), 'nothing made up for it')
        self.assertFalse(os.path.exists(os.path.join(self.dir, 'config.properties')))


class ConfigScriptTest(unittest.TestCase):
    def test_line_separators_are_escaped(self):
        text = 'one two three'
        app = webapp.files(dict(webapp.GENERIC, wallpaperFile=[], bedtimeText=text), 'tests/test_webapp.py')
        script = app['config.js'].decode('utf-8')
        self.assertNotIn(' ', script)
        self.assertNotIn(' ', script)
        self.assertIn('\\u2028', script)
        body = script.split('window.CONFIG = ', 1)[1].rstrip().rstrip(';')
        self.assertEqual(json.loads(body)['bedtimeText'], text, 'the same text once read')
        self.assertNotIn(' ', app['i18n.js'].decode('utf-8'))


# MARK: - The photos' metadata

def segment(marker, body):
    return bytes((0xFF, marker)) + (len(body) + 2).to_bytes(2, 'big') + body


def exif(orientation, order='big'):
    """An EXIF block with an orientation, a GPS position and a camera serial, in this byte order."""
    o = order
    mark = b'MM' if o == 'big' else b'II'

    def entry(tag, kind, count, value):
        return tag.to_bytes(2, o) + kind.to_bytes(2, o) + count.to_bytes(4, o) + value

    ifd0 = (2).to_bytes(2, o) + entry(0x0112, 3, 1, orientation.to_bytes(2, o) + b'\0\0') \
        + entry(0x8825, 4, 1, (38).to_bytes(4, o)) + (0).to_bytes(4, o)   # 8 + 30: the GPS IFD at 38
    gps = (1).to_bytes(2, o) + entry(1, 2, 2, b'N\0\0\0') + (0).to_bytes(4, o)
    return b'Exif\0\0' + mark + (42).to_bytes(2, o) + (8).to_bytes(4, o) + ifd0 + gps + b'GPS 32.0853N SERIAL-SECRET'


SCAN = b'\x12\x34\xff\x00\x56\xff\xd0\x78\x9a'   # coded data with a stuffed 0xFF and a restart marker in it


def photo(orientation=6, order='big', extra=True):
    """A JPEG's structure with every kind of metadata (the picture itself is made up: nothing decodes it here)."""
    parts = [b'\xff\xd8', segment(0xE0, b'JFIF\0\x01\x01\0\0\x01\0\x01\0\0'), segment(0xE1, exif(orientation, order))]
    if extra:
        parts += [segment(0xE1, b'http://ns.adobe.com/xap/1.0/\0<x:xmpmeta>GPSLatitude SECRET</x:xmpmeta>'),
                  segment(0xE2, b'ICC_PROFILE\0\x01\x01display profile'),
                  segment(0xE2, b'MPF\0SECRET second image offsets'),
                  segment(0xED, b'Photoshop 3.0\0IPTC SECRET city'),
                  segment(0xEE, b'Adobe\0\x64\0\0\0\0\x01'),
                  segment(0xFE, b'comment SECRET')]
    parts += [segment(0xDB, b'\0' + bytes(64)), segment(0xC2, b'\x08\0\x01\0\x01\x01\x01\x11\0'),
              segment(0xC4, b'\0' + bytes(16) + b'\x01'), segment(0xDA, b'\x01\x01\0\0\x3f\0'), SCAN,
              segment(0xC4, b'\x10' + bytes(16) + b'\x02'), segment(0xDA, b'\x01\x01\0\0\x3f\0'), SCAN,   # progressive
              b'\xff\xd9',
              b'\xff\xd8' + segment(0xE1, exif(1) + b' depth map SECRET') + b'\xff\xd9']   # a phone's second image
    return b''.join(parts)


def markers(data):
    """The segment markers before the first scan."""
    out, i = [], 2
    while data[i + 1] != 0xDA:
        out.append(data[i + 1])
        i += 2 + int.from_bytes(data[i + 2:i + 4], 'big')
    return out


class MetadataTest(Folder):
    def test_metadata_goes_and_the_picture_stays(self):
        for order in ('big', 'little'):
            clean = webapp.jpeg_without_metadata(photo(6, order), 'photo.jpg')
            self.assertNotIn(b'SECRET', clean)
            self.assertNotIn(b'GPS', clean)
            self.assertNotIn(b'xmpmeta', clean)
            self.assertTrue(clean.startswith(b'\xff\xd8\xff\xe0'), 'JFIF still first')
            self.assertTrue(clean.endswith(b'\xff\xd9'))
            self.assertEqual(clean.count(b'\xff\xd8'), 1, 'the second image is gone')
            self.assertEqual(clean.count(SCAN), 2, 'both scans as they were')
            self.assertIn(b'ICC_PROFILE\0', clean)
            self.assertIn(b'Adobe\0', clean)
            # JFIF, the orientation's own EXIF, the color profile, Adobe's, then the picture's tables.
            self.assertEqual(markers(clean), [0xE0, 0xE1, 0xE2, 0xEE, 0xDB, 0xC2, 0xC4])
            app1 = clean.index(b'\xff\xe1')
            self.assertEqual(webapp.exif_orientation(clean[app1 + 10:]), 6, 'a portrait photo still stands upright')

    def test_nothing_added_when_upright(self):
        clean = webapp.jpeg_without_metadata(photo(1, extra=False), 'photo.jpg')
        self.assertEqual(markers(clean), [0xE0, 0xDB, 0xC2, 0xC4])

    def test_not_a_jpeg(self):
        whole = photo()
        for data, why in ((b'\x89PNG\r\n\x1a\n' + bytes(20), 'is not a JPEG'),
                          (whole[:whole.index(b'\xff\xd9')], 'cut short'),
                          (b'\xff\xd8\xff\xe1\x00\x40Exif', 'damaged')):
            with self.assertRaises(SystemExit) as e:
                webapp.jpeg_without_metadata(data, 'photo.jpg')
            self.assertIn(why, str(e.exception.code))
            self.assertIn('photo.jpg', str(e.exception.code))

    def test_the_build_packs_the_clean_photo(self):
        path = os.path.join(self.dir, 'holiday.jpg')
        with open(path, 'wb') as f:
            f.write(photo())
        app = webapp.files(dict(webapp.GENERIC, wallpaperFile=[path]), 'tests/test_webapp.py')
        self.assertEqual(app['wallpapers/01.jpg'], webapp.jpeg_without_metadata(photo(), path))
        self.assertNotIn(b'SECRET', app['wallpapers/01.jpg'])
        self.assertNotIn(self.dir.encode('utf-8'), app['config.js'], "the photo's path stays out of the app")

    @unittest.skipIf(Image is None, 'Pillow is not installed: the hand-made JPEGs above still checked the stripping')
    def test_a_real_photo_with_pillow(self):
        image = Image.new('RGB', (64, 48))
        for x in range(64):
            for y in range(48):
                image.putpixel((x, y), (x * 4, y * 5, 128))
        info = Image.Exif()
        info[0x0112] = 8
        info[0x010F] = 'SecretCam'
        info.get_ifd(0x8825)[1] = 'N'   # GPSLatitudeRef
        raw = io.BytesIO()
        image.save(raw, 'JPEG', exif=info, quality=90, progressive=True, comment=b'SECRET comment')
        data = raw.getvalue()
        self.assertIn(b'SecretCam', data)
        clean = webapp.jpeg_without_metadata(data, 'real.jpg')
        self.assertNotIn(b'SecretCam', clean)
        self.assertNotIn(b'SECRET', clean)
        before, after = Image.open(io.BytesIO(data)), Image.open(io.BytesIO(clean))
        self.assertEqual(after.getexif().get(0x0112), 8)
        self.assertEqual(dict(after.getexif().get_ifd(0x8825)), {})
        self.assertEqual(after.tobytes(), before.tobytes(), 'the same pixels: nothing compressed again')


class ManifestTest(unittest.TestCase):
    """The page keeps running behind apps and in standby (background-support) whenever home.js watches the power."""

    def background(self, **config):
        return 'background-support="enable"' in build.manifest_for(dict(webapp.GENERIC, **config))

    def test_background_support(self):
        self.assertFalse(self.background())
        self.assertTrue(self.background(homeButton=True))
        self.assertTrue(self.background(bedtime='21:30'))
        self.assertTrue(self.background(morningVolume=15))
        self.assertTrue(self.background(morningVolume=0))
        self.assertFalse(self.background(morningVolume=-1))


if __name__ == '__main__':
    unittest.main()
