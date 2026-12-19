# 東門子英语角 · 英语口语陪练

一个跑在手机浏览器里的英语口语陪练应用：AI 外教用英文陪你自由对话、纠正语法，并给出更自然的说法和中文对照。手机打开链接即可用，也能「添加到主屏幕」当 App 使用。

## 功能

- **AI 实时对话**：围绕 6 大话题、24 道题自由聊，每句英文附中文对照
- **语法批改**：标出每轮回答的明显错误、给出改对句子和更地道的表达（Coach's notes）
- **英文朗读**：预生成磁性男声 + 在线语音合成 + 系统朗读多级兜底
- **语音输入**：浏览器英文听写，识别完自动发送（支持 Safari / Chrome / Edge）
- **对话记录**：保存在本机浏览器，可再听上句、慢速朗读、换话题、复制/导出
- **免费时长 + 解锁**：本机免费体验 10 小时，用完扫码付费后用解锁码续 100 小时
- **PWA**：可添加到手机主屏幕，支持离线缓存页面

## 目录结构

```
index.html                  主页面（界面 + 对话逻辑 + 语音）
server.py                   本地/线上服务端：静态页面 + /api/chat + /api/tts
main.py                     线上启动入口
llm_config.example.json     大模型配置模板（复制为 llm_config.json 使用）
音频与图片资源              audio/ assets/ sdk/
build_single.py             把页面打包成单文件离线版
生成解锁码.py               按天生成付费解锁码
使用说明.md                 详细使用与部署说明
```

## 本地运行

```bash
pip install -r requirements.txt
python main.py
# 打开 http://127.0.0.1:3000
```

或直接 `python server.py`（默认端口 3000，可用环境变量 `PORT` 修改）。

## 配置免费大模型

线上/本地对话默认走 `server.py` 的 `/api/chat`，转发到免费大模型：

1. 复制 `llm_config.example.json` 为 `llm_config.json`
2. 填入智谱开放平台（open.bigmodel.cn）的免费 API Key
3. `llm_config.json` 已在 `.gitignore` 中排除，不会提交到 Git

也支持任意 OpenAI 兼容接口（`base_url` + `api_key` + `model`）。

## 部署说明

- 这是一个需要 Python 运行时的服务（页面 + 对话转发 + 朗读合成），**不是纯静态网站**。
- 可部署到任意支持 Python HTTP 服务、注入 `PORT` 环境变量的平台（本机、云服务器、Render、Railway 等）。
- 发布在线链接后，把链接分享给他人即可使用；对方无需填写任何 Key。

## 说明

- 语音识别依赖浏览器 `SpeechRecognition`：Safari / Chrome / Edge 可用；微信内置浏览器不支持，请点右上角「··· → 在浏览器打开」或直接打字。
- 付费解锁码按天生成，运行 `python 生成解锁码.py` 获取当天码。
