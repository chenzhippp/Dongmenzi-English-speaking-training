@echo off
chcp 936 >nul
cd /d "%~dp0"
title Dongmenzi English
set OPEN_BROWSER=1

where python >nul 2>nul
if errorlevel 1 (
  echo.
  echo [提示] 没有检测到 Python。请先安装 Python 3（安装时勾选 Add python.exe to PATH）：
  echo        https://www.python.org/downloads/
  echo.
  pause
  exit /b 1
)

echo [1/2] 正在检查依赖（第一次运行需要几十秒，之后很快）...
python -m pip install -r requirements.txt -q

echo [2/2] 正在启动，浏览器马上会自动打开 http://127.0.0.1:3000
echo 使用期间请不要关闭这个黑窗口；关闭它就会停止服务。
echo.
python main.py

echo.
echo 服务已停止。
pause
