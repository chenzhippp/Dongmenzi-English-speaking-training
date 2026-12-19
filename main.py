# -*- coding: utf-8 -*-
"""启动入口：托管环境默认执行 `python main.py`（监听 $PORT），实际逻辑都在 server.py。

本地双击 启动.bat / 启动.command 时会设置 OPEN_BROWSER=1，启动后自动打开浏览器。
"""
import os
import threading
import webbrowser

from server import main


def _open_browser_later():
    port = os.environ.get("PORT", "3000")
    url = "http://127.0.0.1:%s" % port
    threading.Timer(1.5, lambda: webbrowser.open(url)).start()


if __name__ == "__main__":
    if os.environ.get("OPEN_BROWSER") == "1":
        _open_browser_later()
    try:
        main()
    except OSError as e:
        msg = str(e)
        if "10048" in msg or "Address already in use" in msg:
            port = os.environ.get("PORT", "3000")
            print("\n[czp] 端口被占用：可能已经启动过一个了，直接打开 http://127.0.0.1:%s 即可。" % port)
            print("[czp] 如果想同时开第二个，请先设置环境变量 PORT（例如 set PORT=3001）。")
        else:
            raise
