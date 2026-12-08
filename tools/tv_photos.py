"""Turns a folder of photos into 1920x1080 wallpapers for wallpaper= in config.properties.

    python tools/tv_photos.py <photos folder> <out folder>

Landscape photos fill the screen. Portrait ones show whole at full height on the right, melting into a blurred copy of
their own left edge, so the clock on the left stays readable. Needs Pillow (pip install pillow).
"""
import os
import sys

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

W, H = 1920, 1080


def landscape(im):
    return ImageOps.fit(im, (W, H), Image.LANCZOS, centering=(0.5, 0.4))


def portrait(im):
    fg = im.resize((max(1, int(im.width * H / im.height)), H), Image.LANCZOS)
    edge = fg.crop((0, 0, max(1, fg.width // 5), H)).resize((W, H), Image.LANCZOS)
    bg = ImageEnhance.Brightness(edge.filter(ImageFilter.GaussianBlur(60))).enhance(0.8)
    fade = min(260, fg.width // 3)
    mask = Image.new('L', fg.size, 255)
    mask.paste(Image.linear_gradient('L').rotate(90, expand=True).resize((fade, H)), (0, 0))
    bg.paste(fg, (W - fg.width, 0), mask)
    return bg


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, dst = sys.argv[1], sys.argv[2]
    os.makedirs(dst, exist_ok=True)
    names = sorted(n for n in os.listdir(src) if n.lower().endswith(('.jpg', '.jpeg', '.png')))
    for i, name in enumerate(names, 1):
        im = ImageOps.exif_transpose(Image.open(os.path.join(src, name))).convert('RGB')
        out = landscape(im) if im.width / im.height >= 1.3 else portrait(im)
        out.save(os.path.join(dst, '%02d.jpg' % i), quality=88)
        print('%02d.jpg  <-  %s' % (i, name))
    print('%d photos in %s' % (len(names), dst))


if __name__ == '__main__':
    main()
