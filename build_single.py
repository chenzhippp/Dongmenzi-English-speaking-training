# -*- coding: utf-8 -*-
"""由 index.html 生成「单文件版」：把头像内嵌为 data URI，去掉对 assets/ 和 manifest 的引用。
用法：在 czp-mobile 目录下执行  python build_single.py
"""
import base64
import io
import re

from PIL import Image

SRC = "index.html"
OUT = "CZP口语陪练-单文件版.html"
AVATAR = "assets/czp.jpg"


def main():
    html = open(SRC, encoding="utf-8").read()

    img = Image.open(AVATAR).convert("RGB")
    w, h = img.size
    nw = 260
    img = img.resize((nw, round(h * nw / w)), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=82, optimize=True)
    uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")

    single = html.replace("./assets/czp.jpg", uri)

    # 付款码同样内嵌（单文件版也能显示解锁弹窗里的二维码）
    if "./assets/pay-qr.jpg" in single:
        pay = Image.open("assets/pay-qr.jpg").convert("RGB")
        pw = 520
        if pay.size[0] > pw:
            pay = pay.resize((pw, round(pay.size[1] * pw / pay.size[0])), Image.LANCZOS)
        pb = io.BytesIO()
        pay.save(pb, "JPEG", quality=86, optimize=True)
        puri = "data:image/jpeg;base64," + base64.b64encode(pb.getvalue()).decode("ascii")
        single = single.replace("./assets/pay-qr.jpg", puri)

    # 若页面引用了顶部画报 jazz.jpg，同样内嵌（当前已取消画报，可缺省）
    if "./assets/jazz.jpg" in single:
        jazz = Image.open("assets/jazz.jpg").convert("RGB")
        jb = io.BytesIO()
        jazz.save(jb, "JPEG", quality=82, optimize=True)
        juri = "data:image/jpeg;base64," + base64.b64encode(jb.getvalue()).decode("ascii")
        single = single.replace("./assets/jazz.jpg", juri)
    for pat in (
        r'\n<link rel="manifest"[^>]*>',
        r'\n<link rel="apple-touch-icon"[^>]*>',
        r'\n<link rel="icon"[^>]*>',
    ):
        single = re.sub(pat, "", single)

    # 单文件不带 sw.js，关闭 Service Worker 注册
    single = single.replace(
        "if('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost' || location.hostname === '127.0.0.1')){",
        "if(false && 'serviceWorker' in navigator){",
    )
    # 单文件版没有 audio/ 目录，预生成音频走在线语音兜底
    single = single.replace("const AUDIO_BASE = './audio/';", "const AUDIO_BASE = '';")

    # 把云服务 SDK（IIFE 全局构建）内联进单文件版
    sdk_js = open("sdk/workbuddy-cloud-sdk.global.js", encoding="utf-8").read()
    sdk_js = sdk_js.replace("</script>", "<\\/script>")
    tag = '<script src="./sdk/workbuddy-cloud-sdk.global.js"></script>'
    assert tag in single, "找不到 SDK script 标签"
    single = single.replace(tag, "<script>" + sdk_js + "</script>")
    assert "./sdk/" not in single, "单文件里仍引用外部 sdk 文件"
    assert "./assets/" not in single, "仍有未内嵌的资源引用"
    open(OUT, "w", encoding="utf-8").write(single)
    print("已生成", OUT, len(single), "字符")


if __name__ == "__main__":
    main()
