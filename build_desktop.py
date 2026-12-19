# -*- coding: utf-8 -*-
"""把「東門子英语角」打包成 Windows 单文件桌面软件（dist/東門子英语角.exe）。

用法（在 czp-english-free 目录下）：
    pip install pyinstaller
    python build_desktop.py

产物 dist/東門子英语角.exe 自包含 Python 运行时、依赖、页面、音频与 Key，双击即用：
  自带本地服务（仅监听 127.0.0.1 随机端口）+ Edge/Chrome 应用窗口（无地址栏），
  关闭窗口自动结束进程；首次对话需要联网（大模型 + 在线朗读）。
"""
import os
import subprocess
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
NAME = "東門子英语角"
BUILD_DIR = os.path.join(ROOT, "build_desktop")
ICON = os.path.join(BUILD_DIR, "app.ico")


def make_icon():
    os.makedirs(BUILD_DIR, exist_ok=True)
    img = Image.open(os.path.join(ROOT, "assets", "icon-512.png")).convert("RGBA")
    img = img.resize((256, 256), Image.LANCZOS)
    img.save(ICON, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])


def main():
    make_icon()
    data = [
        ("index.html", "."),
        ("sw.js", "."),
        ("manifest.webmanifest", "."),
        ("llm_config.json", "."),
        ("assets", "assets"),
        ("audio", "audio"),
        ("sdk", "sdk"),
    ]
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onefile", "--windowed",
        "--name", NAME,
        "--icon", ICON,
        "--collect-all", "edge_tts",
        "--distpath", os.path.join(ROOT, "dist"),
        "--workpath", os.path.join(BUILD_DIR, "work"),
        "--specpath", BUILD_DIR,
    ]
    for src, dst in data:
        cmd += ["--add-data", "%s;%s" % (os.path.join(ROOT, src), dst)]
    cmd.append(os.path.join(ROOT, "desktop_launcher.py"))
    print("Running:", " ".join(cmd))
    r = subprocess.run(cmd, cwd=ROOT)
    if r.returncode != 0:
        sys.exit(r.returncode)
    exe = os.path.join(ROOT, "dist", NAME + ".exe")
    print("OK ->", exe, "%.1f MB" % (os.path.getsize(exe) / 1024 / 1024))


if __name__ == "__main__":
    main()
