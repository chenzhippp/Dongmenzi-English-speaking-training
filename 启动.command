#!/bin/bash
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo "[提示] 没有检测到 Python 3，请先到 https://www.python.org/downloads/ 安装"
  read -r -p "按回车退出..."
  exit 1
fi
echo "[1/2] 检查依赖..."
python3 -m pip install -r requirements.txt -q
echo "[2/2] 启动中，浏览器会自动打开 http://127.0.0.1:3000 （关闭本窗口即停止）"
OPEN_BROWSER=1 python3 main.py
