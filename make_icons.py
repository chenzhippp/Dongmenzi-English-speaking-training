# -*- coding: utf-8 -*-
"""生成手机桌面图标（PWA / 添加到主屏幕）：
深色暖光底 + 圆形头像 + 金环，输出 180/192/512 及 maskable-512。
用法：python make_icons.py
"""
import math
from PIL import Image, ImageDraw, ImageFilter

SRC = "assets/czp.jpg"
OUT = "assets"
GOLD = (226, 171, 95)


def face_square():
    im = Image.open(SRC).convert("RGB")
    w, h = im.size
    side = min(w, h)
    x0 = (w - side) // 2
    # 与页面头像 object-position:center 22% 一致
    y0 = round((h - side) * 0.22)
    return im.crop((x0, y0, x0 + side, y0 + side))


def bg(size):
    # 深色底 + 暖色中心光晕
    base = Image.new("RGB", (size, size), (14, 13, 12))
    px = base.load()
    cx = cy = (size - 1) / 2
    maxr = math.hypot(cx, cy)
    for y in range(size):
        for x in range(size):
            r = math.hypot(x - cx, y - cy) / maxr
            t = max(0.0, 1 - r) ** 2
            px[x, y] = (
                min(255, round(14 + 34 * t)),
                min(255, round(13 + 24 * t)),
                min(255, round(12 + 13 * t)),
            )
    return base


def make_icon(size, avatar_ratio=0.76, ring_ratio=0.018, maskable=False):
    S = 2  # 超采样
    N = size * S
    canvas = bg(N).convert("RGBA")
    d = avatar_ratio * N / 2
    ring = max(2 * S, round(ring_ratio * N))
    cx = cy = N / 2

    # 头像投影
    sh = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    pad = round(0.012 * N)
    sd.ellipse([cx - d - pad, cy - d - pad + 0.012 * N, cx + d + pad, cy + d + pad + 0.012 * N], fill=(0, 0, 0, 190))
    sh = sh.filter(ImageFilter.GaussianBlur(max(4, round(0.022 * N))))
    canvas = Image.alpha_composite(canvas, sh)

    # 外圈淡金晕
    halo = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hr = d + ring + 0.034 * N
    hd.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], outline=GOLD + (60,), width=max(2, round(0.006 * N)))
    halo = halo.filter(ImageFilter.GaussianBlur(max(1, round(0.004 * N))))
    canvas = Image.alpha_composite(canvas, halo)

    # 头像圆片
    face = face_square().resize((N, N), Image.LANCZOS)
    mask = Image.new("L", (N, N), 0)
    ImageDraw.Draw(mask).ellipse([cx - d, cy - d, cx + d, cy + d], fill=255)
    canvas.paste(face, (0, 0), mask)

    # 金环
    ring_layer = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring_layer)
    rd.ellipse([cx - d, cy - d, cx + d, cy + d], outline=GOLD + (255,), width=ring)
    canvas = Image.alpha_composite(canvas, ring_layer)

    # 顶部轻高光，让金环有点质感
    hi = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    hd2 = ImageDraw.Draw(hi)
    rr = d - ring / 2
    hd2.arc([cx - rr, cy - rr, cx + rr, cy + rr], 200, 330, fill=(255, 232, 196, 120), width=max(2, round(0.008 * N)))
    hi = hi.filter(ImageFilter.GaussianBlur(max(1, round(0.003 * N))))
    canvas = Image.alpha_composite(canvas, hi)

    out = canvas.convert("RGB").resize((size, size), Image.LANCZOS)
    return out


make_icon(512, 0.76, 0.018).save(f"{OUT}/icon-512.png", optimize=True)
make_icon(192, 0.76, 0.018).save(f"{OUT}/icon-192.png", optimize=True)
make_icon(180, 0.76, 0.018).save(f"{OUT}/icon-180.png", optimize=True)
# maskable：主体收在中心安全区（直径约 60%）
make_icon(512, 0.58, 0.014, maskable=True).save(f"{OUT}/icon-maskable-512.png", optimize=True)
print("icons done")
