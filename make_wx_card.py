# -*- coding: utf-8 -*-
"""生成「微信发送用」分享海报（图片）：深色金环头像 + 名称 + 可扫描二维码。
用法：python make_wx_card.py
输出：项目根目录 微信分享卡片.png（750x1280，直接发到微信聊天即可）
"""
import math
import qrcode
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC = "assets/czp.jpg"
OUT = "../微信分享卡片.png"
URL = "https://czp-speaking-coach.app.workbuddy.host/?sharecode=RPLAYXCLJ7"
W, H = 750, 1280
GOLD = (226, 171, 95)
CREAM = (253, 247, 234)
S = 2  # 超采样


def face_square():
    im = Image.open(SRC).convert("RGB")
    w, h = im.size
    side = min(w, h)
    x0 = (w - side) // 2
    y0 = round((h - side) * 0.22)
    return im.crop((x0, y0, x0 + side, y0 + side))


def background(w, h):
    img = Image.new("RGB", (w, h), (12, 11, 10))
    px = img.load()
    cx, cy = w * 0.5, h * 0.19
    maxr = h * 0.62
    for y in range(h):
        for x in range(w):
            r = math.hypot(x - cx, y - cy) / maxr
            t = max(0.0, 1 - r) ** 2
            px[x, y] = (
                min(255, round(16 + 48 * t)),
                min(255, round(14 + 33 * t)),
                min(255, round(12 + 17 * t)),
            )
    return img


def font(path, size):
    return ImageFont.truetype(path, size)


def main():
    w, h = W * S, H * S
    canvas = background(w, h).convert("RGBA")
    dr = ImageDraw.Draw(canvas)

    # ---- 头像 ----
    cx, cy, d = w / 2, 232 * S, 236 * S / 2
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([cx - d - 10 * S, cy - d - 10 * S + 14 * S, cx + d + 10 * S, cy + d + 14 * S + 10 * S], fill=(0, 0, 0, 180))
    sh = sh.filter(ImageFilter.GaussianBlur(20 * S))
    canvas = Image.alpha_composite(canvas, sh)

    halo = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse([cx - d - 9 * S, cy - d - 9 * S, cx + d + 9 * S, cy + d + 9 * S], outline=GOLD + (110,), width=8 * S)
    halo = halo.filter(ImageFilter.GaussianBlur(10 * S))
    canvas = Image.alpha_composite(canvas, halo)

    face = face_square().resize((int(d * 2), int(d * 2)), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", face.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, face.size[0] - 1, face.size[1] - 1], fill=255)
    canvas.paste(face, (int(cx - d), int(cy - d)), mask)
    dr = ImageDraw.Draw(canvas)
    dr.ellipse([cx - d, cy - d, cx + d, cy + d], outline=GOLD + (255,), width=5 * S)

    # ---- 文字 ----
    def center_text(y, text, f, fill):
        bb = dr.textbbox((0, 0), text, font=f)
        dr.text((w / 2 - (bb[2] - bb[0]) / 2, y), text, font=f, fill=fill)

    center_text(388 * S, "東門子英语角", font("C:/Windows/Fonts/msyhbd.ttc", 64 * S), CREAM)
    center_text(492 * S, "AI 英语口语陪练 · 磁性男声陪你聊", font("C:/Windows/Fonts/msyh.ttc", 30 * S), (232, 199, 150))
    center_text(566 * S, "随时开聊   ·   逐句纠错   ·   点开就能说", font("C:/Windows/Fonts/msyh.ttc", 25 * S), (176, 160, 139))

    # ---- 二维码白卡 ----
    qcard = [145 * S, 646 * S, 605 * S, 1132 * S]
    sh2 = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh2).rounded_rectangle([qcard[0], qcard[1] + 10 * S, qcard[2], qcard[3] + 18 * S], radius=30 * S, fill=(0, 0, 0, 170))
    sh2 = sh2.filter(ImageFilter.GaussianBlur(16 * S))
    canvas = Image.alpha_composite(canvas, sh2)
    dr = ImageDraw.Draw(canvas)
    dr.rounded_rectangle(qcard, radius=30 * S, fill=(250, 247, 241, 255), outline=(226, 171, 95, 120), width=2 * S)

    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=2)
    qr.add_data(URL)
    qr.make(fit=True)
    qimg = qr.make_image(fill_color=(24, 20, 17), back_color=(250, 247, 241)).convert("RGB")
    target = 336 * S
    qimg = qimg.resize((target, target), Image.NEAREST)
    canvas.paste(qimg, (int((w - target) / 2), 676 * S))

    center_text(1026 * S, "微信扫一扫 · 长按识别二维码", font("C:/Windows/Fonts/msyhbd.ttc", 27 * S), (72, 60, 48))
    center_text(1070 * S, "也可以把链接复制给家人，点开就能用", font("C:/Windows/Fonts/msyh.ttc", 21 * S), (138, 122, 104))

    center_text(1192 * S, "東門子英语角  ·  软件开发者：czp0070", font("C:/Windows/Fonts/msyh.ttc", 22 * S), (146, 132, 114))

    out = canvas.convert("RGB").resize((W, H), Image.LANCZOS)
    out.save(OUT, "PNG", optimize=True)
    print("已生成", OUT, out.size)


if __name__ == "__main__":
    main()
