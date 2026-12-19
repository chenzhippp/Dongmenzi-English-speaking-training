# -*- coding: utf-8 -*-
"""Windows 桌面版启动器（被 build_desktop.py 用 PyInstaller 打包成 exe）。

做的事：
  1. 把内置的 server.py 起在 127.0.0.1 的随机空闲端口（只监听本机）；
  2. 用 Microsoft Edge / Chrome 的「应用窗口」打开页面（没有地址栏，像原生软件）；
  3. 关闭窗口时自动停掉本地服务、清理进程，不留后台。

调试：设环境变量 CZP_NO_BROWSER=1 只起服务不开浏览器；日志在 %LOCALAPPDATA%\\DongmenziEnglish\\app.log
"""
import ctypes
import os
import subprocess
import sys
import threading
import time
import traceback
import urllib.request

APP_TITLE = "東門子英语角"
DATA_DIR_NAME = "DongmenziEnglish"


def data_dir():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    d = os.path.join(base, DATA_DIR_NAME)
    os.makedirs(d, exist_ok=True)
    return d


def resource_dir():
    """PyInstaller 单文件模式解包目录；源码运行则是当前目录。"""
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def msg_box(text, error=False):
    try:
        ctypes.windll.user32.MessageBoxW(0, text, APP_TITLE, 0x10 if error else 0x40)
    except Exception:
        pass


def find_browser():
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    local = os.environ.get("LOCALAPPDATA", "")
    cands = [
        os.path.join(pf86, "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(pf, "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(local, "Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join(pf, "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(pf86, "Google", "Chrome", "Application", "chrome.exe"),
        os.path.join(local, "Google", "Chrome", "Application", "chrome.exe"),
    ]
    for c in cands:
        if os.path.isfile(c):
            return c
    return None


def alive_url(port_file):
    """已有实例在跑就直接复用它的地址（只开一个新窗口）。"""
    try:
        with open(port_file, "r", encoding="utf-8") as f:
            url = f.read().strip()
        if not url:
            return None
        with urllib.request.urlopen(url + "/api/health", timeout=1.2) as r:
            return url if r.status == 200 else None
    except Exception:
        return None


def main():
    data = data_dir()
    log_path = os.path.join(data, "app.log")
    logf = open(log_path, "a", encoding="utf-8", buffering=1)
    sys.stdout = logf
    sys.stderr = logf
    print("\n==== desktop launcher start %s ====" % time.strftime("%Y-%m-%d %H:%M:%S"))

    res = resource_dir()
    if res not in sys.path:
        sys.path.insert(0, res)
    import server as srv

    port_file = os.path.join(data, "port.txt")
    url = alive_url(port_file)
    owner = False
    httpd = None

    if url is None:
        srv.ROOT = res
        srv.LLM_CONFIG_FILES = [os.path.join(res, "llm_config.json"), os.path.join(res, ".llm_config.json")]
        srv.ThreadingHTTPServer.allow_reuse_address = True
        httpd = srv.ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
        port = httpd.server_address[1]
        url = "http://127.0.0.1:%d" % port
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        owner = True
        try:
            with open(port_file, "w", encoding="utf-8") as f:
                f.write(url)
        except OSError:
            pass
        print("[desktop] local server:", url, "key:", bool(srv.llm_providers()))
    else:
        print("[desktop] reuse running instance:", url)

    if os.environ.get("CZP_NO_BROWSER") == "1":
        print("[desktop] CZP_NO_BROWSER=1, keep serving")
        while True:
            time.sleep(3600)

    browser = find_browser()
    if not browser:
        msg_box("没找到 Microsoft Edge 或 Chrome，无法打开应用窗口。\n请先安装 Edge 后再双击本软件。", error=True)
        if owner:
            try:
                os.remove(port_file)
            except OSError:
                pass
        return 0

    profile = os.path.join(data, "BrowserProfile")
    args = [
        browser,
        "--app=" + url,
        "--user-data-dir=" + profile,
        "--window-size=470,900",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-features=Translate,msEdgeTranslate",
    ]
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("[desktop] browser pid:", proc.pid, browser)
    proc.wait()
    print("[desktop] browser window closed")

    if owner:
        try:
            os.remove(port_file)
        except OSError:
            pass
        if httpd is not None:
            try:
                httpd.shutdown()
                httpd.server_close()
            except Exception:
                pass
    return 0


if __name__ == "__main__":
    try:
        main()
    except Exception:
        tb = traceback.format_exc()
        try:
            print(tb)
        except Exception:
            pass
        msg_box("启动失败：\n\n" + tb[-700:] + "\n\n日志：%LOCALAPPDATA%\\DongmenziEnglish\\app.log", error=True)
        sys.exit(1)
