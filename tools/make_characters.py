"""캐릭터 보드(마음이·자람이)에서 포즈별로 잘라 배경을 지우고, 앱에 쓰는 에셋을 만든다.

- 입력: attachments/2026-12-11/B0E3C3B1-...-83f39baaf7b54eaa90eedca15a7f8a9a.jpg
- 출력: assets/char-*.webp(투명 배경), assets/hero-*.webp, assets/icon-*.png, apple-touch-icon.png
사용: python3 tools/make_characters.py
"""
import os
import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARD = os.path.join(os.path.dirname(os.path.dirname(HERE)),
                     "attachments/2026-12-11/B0E3C3B1-5177-47C9-B055-30D7A9273447-83f39baaf7b54eaa90eedca15a7f8a9a.jpg")
BG = np.array([246, 249, 253], dtype=np.int16)   # BGR (253,249,246)
CREAM = (251, 239, 201)                           # 아이콘 배경 (RGB, 버터옐로)

# 보드에서 잘라 낼 자리 (x, y, w, h) — 여백 포함
BOXES = {
    "maeumi": (392, 158, 292, 352),
    "jarami": (778, 155, 298, 356),
    "maeumi-hi": (376, 600, 180, 198),        # 손 흔들기
    "maeumi-read": (630, 602, 178, 200),      # 책 읽기
    "maeumi-write": (868, 604, 182, 196),     # 연필
    "maeumi-rest": (1120, 596, 232, 196),     # 잠
    "jarami-hi": (376, 812, 184, 202),
    "jarami-read": (628, 814, 180, 204),
    "jarami-write": (866, 815, 186, 200),
    "jarami-rest": (1122, 810, 232, 200),
}


SS = 4  # 4배로 키워 마스크를 만든 뒤 줄여야 테두리가 매끈하다


def cut(name):
    im = cv2.imread(BOARD)
    x, y, w, h = BOXES[name]
    crop = im[y:y + h, x:x + w]
    big = cv2.resize(crop, (w * SS, h * SS), interpolation=cv2.INTER_LANCZOS4)
    diff = np.abs(big.astype(np.int16) - BG).max(axis=2)
    near = (diff <= 12).astype(np.uint8)
    hh, ww = near.shape
    ff = near.copy()
    mask = np.zeros((hh + 2, ww + 2), np.uint8)
    for xx in range(0, ww, 3):
        for yy in (0, hh - 1):
            if ff[yy, xx] == 1:
                cv2.floodFill(ff, mask, (xx, yy), 2)
    for yy in range(0, hh, 3):
        for xx in (0, ww - 1):
            if ff[yy, xx] == 1:
                cv2.floodFill(ff, mask, (xx, yy), 2)
    solid = (ff != 2).astype(np.uint8) * 255
    # 구분선·글자 조각 같은 잡음 덩어리는 뺀다
    n, lab, stats, _ = cv2.connectedComponentsWithStats(solid, 8)
    clean = np.zeros_like(solid)
    for i in range(1, n):
        bx, by, bw, bh, area = stats[i]
        if area < 40 * SS * SS:
            continue
        if bh <= 12 * SS and bw >= 60 * SS:      # 가로 구분선
            continue
        clean[lab == i] = 255
    solid = clean
    solid = cv2.morphologyEx(solid, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    solid = cv2.erode(solid, np.ones((3, 3), np.uint8), iterations=2)   # 크림색 테 제거
    alpha = cv2.GaussianBlur(solid, (0, 0), 3.0)                        # 4배 크기에서 부드럽게
    # 가장자리의 반투명 픽셀은 안쪽 색을 끌어와 채운다(크림색·JPEG 잔재가 회색으로 보이지 않게)
    rgb = big.copy()
    opaque = alpha >= 250
    for _ in range(SS * 2):
        grown, taken = rgb.copy(), opaque.copy()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            srgb = np.roll(rgb, (dy, dx), (0, 1))
            smask = np.roll(opaque, (dy, dx), (0, 1))
            take = (~taken) & smask
            grown[take] = srgb[take]
            taken = taken | take
        rgb, opaque = grown, taken
    rgba = cv2.cvtColor(rgb, cv2.COLOR_BGR2RGBA)
    rgba[:, :, 3] = alpha
    ys, xs = np.where(alpha > 6)
    rgba = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return Image.fromarray(rgba, "RGBA")


def up(img, scale):
    """SS 배로 만든 원본을 원래 크기 기준 scale 배로 줄인다."""
    w, h = img.size
    return img.resize((max(1, round(w * scale / SS)), max(1, round(h * scale / SS))), Image.LANCZOS)


def save(img, name):
    path = os.path.join(HERE, "assets", name)
    img.save(path, "WEBP", quality=93, method=6)
    print("%-26s %sx%s" % (name, img.width, img.height))


def fit_h(img, h):
    return img.resize((max(1, round(img.width * h / img.height)), h), Image.LANCZOS)


def compose(items, gap=0, pad=0):
    """(이미지, x비율) 목록을 아래를 맞춰 나란히 놓는다."""
    items = sorted(items, key=lambda it: it[1])
    h = max(i.height for i, _ in items)
    w = sum(i.width for i, _ in items) + gap * (len(items) - 1)
    out = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    x = pad
    for i, _ in items:
        out.alpha_composite(i, (x, pad + h - i.height))
        x += i.width + gap
    return out.crop(out.getbbox())


def icon(chars, size=1024, pad_ratio=0.10):
    """크림 배경 위에 캐릭터를 나란히 둔 앱 아이콘."""
    inner = int(size * (1 - pad_ratio * 2))
    imgs = [up(c, 1.0) for c in chars]
    body = compose([(i, n) for n, i in enumerate(imgs)], gap=int(size * 0.03))
    scale = min(inner / body.width, inner / body.height)
    body = body.resize((max(1, int(body.width * scale)), max(1, int(body.height * scale))), Image.LANCZOS)
    canvas = Image.new("RGBA", (size, size), CREAM + (255,))
    canvas.alpha_composite(body, ((size - body.width) // 2, int((size - body.height) / 2) + int(size * 0.02)))
    return canvas.convert("RGB")


def main():
    a = os.path.join(HERE, "assets")
    parts = {k: cut(k) for k in BOXES}

    # 포즈 에셋 (투명 배경, 화면에서 작게 쓰므로 2배로 키워 둔다)
    for name in ["maeumi", "jarami"]:
        save(up(parts[name], 1.0), "char-%s.webp" % name)
    for name, out in [("maeumi-write", "pose-write"), ("jarami-write", "pose-write-jarami"),
                      ("maeumi-read", "pose-read"), ("jarami-read", "pose-read-jarami"),
                      ("maeumi-rest", "pose-rest"), ("jarami-rest", "pose-rest-jarami"),
                      ("maeumi-hi", "pose-hi"), ("jarami-hi", "pose-hi-jarami")]:
        save(up(parts[name], 2.0), "%s.webp" % out)

    # 홈 히어로: 마음이 + 자람이 나란히
    pair = compose([(parts["maeumi"], 0), (parts["jarami"], 1)], gap=18 * SS)
    save(up(pair, 2.0), "hero-parent-alpha.webp")
    # 자람교실: 마음이와 함께, 연필을 든 자람이
    mj_h = parts["maeumi"].height
    save(up(compose([(parts["maeumi"], 0), (fit_h(parts["jarami-write"], int(mj_h * 0.86)), 1)], gap=8 * SS), 2.0), "hero-student-alpha.webp")
    # 교육과정·성장기록·휴식에서 쓰는 조합
    save(up(compose([(parts["maeumi-read"], 0), (parts["jarami-read"], 1)], gap=10 * SS), 2.0), "reading-pair.webp")

    # 앱 아이콘
    ic = icon([parts["maeumi"], parts["jarami"]])
    for px, nm in [(1024, "icon-1024.png"), (512, "icon-512.png"), (192, "icon-192.png"),
                   (180, "apple-touch-icon.png"), (32, "icon-32.png")]:
        ic.resize((px, px), Image.LANCZOS).save(os.path.join(a, nm))
    ic.resize((180, 180), Image.LANCZOS).save(os.path.join(a, "icon-180.png"))
    print("icons written")


if __name__ == "__main__":
    main()
