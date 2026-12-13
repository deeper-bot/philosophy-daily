# -*- coding: utf-8 -*-
"""程序化封面：低饱和、留白多、画面不含文字（公众号上传后不涉及文字渲染问题）。"""
import random
from io import BytesIO

from PIL import Image, ImageDraw

BG = (251, 250, 248)
MAIN = (61, 90, 87)
ACCENT = (201, 114, 79)
GREY = (228, 224, 217)


def _canvas(w, h, scale=2):
    im = Image.new("RGB", (w * scale, h * scale), BG)
    return im, ImageDraw.Draw(im, "RGBA"), scale


def make_cover(w, h, seed, variant=None):
    im, d, s = _canvas(w, h)
    W, H = w * s, h * s
    rnd = random.Random(seed)
    variant = variant or rnd.choice((1, 2, 3))

    if variant == 1:
        r = int(min(W, H) * 0.52)
        d.ellipse([-r * 0.35, H - r * 1.05, r * 0.9, H + r * 0.12], fill=MAIN + (58,))
        d.ellipse([W - r * 0.42, -r * 0.3, W + r * 0.18, r * 0.9], fill=ACCENT + (120,))
        y = int(H * 0.72)
        d.line([(int(W * 0.08), y), (int(W * 0.46), y)], fill=MAIN + (110,), width=max(2, s * 2))

    elif variant == 2:
        bw = int(W * 0.26)
        d.rectangle([W - bw, 0, W, H], fill=MAIN + (46,))
        r1 = int(min(W, H) * 0.30)
        cx, cy = int(W * 0.28), int(H * 0.52)
        d.ellipse([cx - r1, cy - r1, cx + r1, cy + r1], outline=MAIN + (150,), width=max(2, s * 2))
        r2 = int(r1 * 0.52)
        d.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], fill=ACCENT + (140,))
        d.line([(0, int(H * 0.16)), (int(W * 0.6), int(H * 0.16))], fill=GREY, width=max(2, s * 2))

    else:
        r = int(min(W, H) * 0.64)
        cx, cy = int(W * 0.66), int(H * 0.98)
        d.ellipse([cx - r * 0.62, cy - r, cx + r * 0.92, cy + r * 0.58], fill=MAIN + (70,))
        r2 = int(min(W, H) * 0.17)
        d.ellipse([int(W * 0.11), int(H * 0.24), int(W * 0.11) + r2, int(H * 0.24) + r2],
                  fill=ACCENT + (150,))
        y = int(H * 0.80)
        d.line([(int(W * 0.11), y), (int(W * 0.33), y)], fill=MAIN + (165,), width=max(2, s * 3))

    im = im.resize((w, h), Image.LANCZOS)
    buf = BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def make_pair(seed):
    return make_cover(1536, 653, seed), make_cover(900, 900, seed + 7)
