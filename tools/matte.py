import sys
from PIL import Image, ImageDraw, ImageFilter

def matte(src, dst, thresh=32):
    im = Image.open(src).convert('RGBA')
    w, h = im.size
    work = im.convert('RGB').copy()
    key = (255, 0, 255)
    for xy in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        ImageDraw.floodfill(work, xy, key, thresh=thresh)
    px = work.load()
    out = im.copy()
    opx = out.load()
    for y in range(h):
        for x in range(w):
            if px[x, y] == key:
                opx[x, y] = (0, 0, 0, 0)
            else:
                r, g, b, a = opx[x, y]
                # soften leftover white fringe: pixels near white keep alpha
                opx[x, y] = (r, g, b, 255)
    bbox = out.getbbox()
    if bbox:
        out = out.crop(bbox)
    out.save(dst)
    return out

if __name__ == '__main__':
    matte(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 32)
