# -*- coding: utf-8 -*-
"""生成微信分享卡片缩略图 assets/share-500.jpg（500x500）：
深色暖光底 + 金环圆头像 + 「東門子英语角 / AI 英语口语陪练」。
用法：python make_share.py
"""
import math
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC = "assets/czp.jpg"
OUT = "assets/share-500.jpg"
SIZE = 500
GOLD = (226, 171, 95)
CREAM = (253, 247, 234)


def face_square():
    im = Image.open(SRC).convert("RGB")
    w, h = im.size
    side = min(w, h)
    x0 = (w - side) // 2
    y0 = round((h - side) * 0.22)
    return im.crop((x0, y0, x0 + side, y0 + side))


def bg(n):
    base = Image.new("RGB", (n, n), (14, 13, 12))
    px = base.load()
    cx, cy = (n - 1) / 2, (n - 1) * 0.38
    maxr = math.hypot(cx, cy) * 1.15
    for y in range(n):
        for x in range(n):
            r = math.hypot(x - cx, y - cy) / maxr
            t = max(0.0, 1 - r) ** 2
            px[x, y] = (
                min(255, round(16 + 40 * t)),
                min(255, round(14 + 28 * t)),
                min(255, round(12 + 15 * t)),
            )
    return base


def font(path, size, index=0):
    return ImageFont.truetype(path, size, index=index)


def main():
    S = 2
    N = SIZE * S
    canvas = bg(N).convert("RGBA")
    cx = N / 2
    d = 232 * S / 2          # 头像直径约 232px
    cy = 190 * S

    # 头像阴影
    sh = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    pad = 8 * S
    sd.ellipse([cx - d - pad, cy - d - pad + 10 * S, cx + d + pad, cy + d + pad + 10 * S], fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(16 * S))
    canvas = Image.alpha_composite(canvas, sh)

    # 金色外环光晕
    halo = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([cx - d - 5 * S, cy - d - 5 * S, cx + d + 5 * S, cy + d + 5 * S], outline=(226, 171, 95, 90), width=5 * S)
    halo = halo.filter(ImageFilter.GaussianBlur(7 * S))
    canvas = Image.alpha_composite(canvas, halo)

    # 头像
    face = face_square().resize((int(d * 2), int(d * 2)), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", face.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, face.size[0] - 1, face.size[1] - 1], fill=255)
    canvas.paste(face, (int(cx - d), int(cy - d)), mask)
    dr = ImageDraw.Draw(canvas)
    dr.ellipse([cx - d, cy - d, cx + d, cy + d], outline=GOLD + (255,), width=4 * S)

    # 文字
    f_title = font("C:/Windows/Fonts/msyhbd.ttc", 46 * S)
    f_sub = font("C:/Windows/Fonts/msyh.ttc", 24 * S)
    title = "東門子英语角"
    tb = dr.textbbox((0, 0), title, font=f_title)
    dr.text((cx - (tb[2] - tb[0]) / 2, 336 * S), title, font=f_title, fill=CREAM)
    sub = "AI 英语口语陪练 · 磁性男声陪你聊"
    sb = dr.textbbox((0, 0), sub, font=f_sub)
    dr.text((cx - (sb[2] - sb[0]) / 2, 412 * S), sub, font=f_sub, fill=(226, 196, 148))

    out = canvas.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
    out.save(OUT, "JPEG", quality=90, optimize=True)
    print("已生成", OUT)


if __name__ == "__main__":
    main()
