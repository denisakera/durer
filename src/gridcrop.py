"""Render a crop of the plate with a coordinate grid (full-res pixel coords) for manual digitising."""
import sys
from PIL import Image, ImageDraw, ImageFont
import os
src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'DP815897.jpg')
def gridcrop(x0, y0, x1, y1, out, step=100, scale=1.0):
    im = Image.open(src).convert('RGB').crop((x0, y0, x1, y1))
    if scale != 1.0:
        im = im.resize((int(im.width*scale), int(im.height*scale)), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    try: font = ImageFont.truetype('arial.ttf', 14)
    except Exception: font = None
    gx = (x0 // step + 1) * step
    while gx < x1:
        X = (gx - x0) * scale
        d.line([(X, 0), (X, im.height)], fill=(255, 0, 0) if gx % 500 == 0 else (255, 150, 150), width=1)
        d.text((X + 2, 2), str(gx), fill=(200, 0, 0), font=font)
        gx += step
    gy = (y0 // step + 1) * step
    while gy < y1:
        Y = (gy - y0) * scale
        d.line([(0, Y), (im.width, Y)], fill=(0, 0, 255) if gy % 500 == 0 else (150, 150, 255), width=1)
        d.text((2, Y + 2), str(gy), fill=(0, 0, 200), font=font)
        gy += step
    im.save(out)
if __name__ == '__main__':
    x0, y0, x1, y1 = map(int, sys.argv[1:5]); out = sys.argv[5]
    step = int(sys.argv[6]) if len(sys.argv) > 6 else 100
    scale = float(sys.argv[7]) if len(sys.argv) > 7 else 1.0
    gridcrop(x0, y0, x1, y1, out, step, scale)
