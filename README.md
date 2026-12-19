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

> **从 GitHub 下载后直接运行前，必须先做两件事**，否则页面会提示“没有网络 / 模型没回话 / 还没配置 Key”：
> 1. `pip install -r requirements.txt`
> 2. 复制 `llm_config.example.json` 为 `llm_config.json`，填入你自己的智谱免费 API Key（`llm_config.json` 被 `.gitignore` 排除，**GitHub 上下载的包里不包含它**）

```bash
pip install -r requirements.txt
# 复制 llm_config.example.json → llm_config.json 并填入 ZHIPU 免费 Key（或 set ZHIPU_API_KEY=...）
python main.py
# 用浏览器打开 http://127.0.0.1:3000 （不要直接双击 index.html）
```

或直接 `python server.py`（默认端口 3000，可用环境变量 `PORT` 修改）。

**下载后运行常见的三个问题**

| 页面提示 | 原因 | 解决 |
|---|---|---|
| “网络好像断开了 / 没有网络 / 未连接本地服务” | 直接双击打开了 `index.html`（`file://`），没有服务端；或没启动 `python main.py` | 先在项目目录运行 `python main.py`，浏览器访问 `http://127.0.0.1:3000` |
| “还没配置大模型 Key / 模型没回话 / 连不上模型” | 缺少 `llm_config.json`（GitHub 仓库不含 Key），服务端没有可用模型通道 | 复制 `llm_config.example.json` 为 `llm_config.json` 填智谱免费 Key（或设环境变量 `ZHIPU_API_KEY`），重启服务 |
| 终端报 `No module named edge_tts` / 启动即退出 | 没装依赖 | `pip install -r requirements.txt` |

启动时终端也会打印提示：没配 Key 会明确显示“还没配置大模型 Key，AI 对话不可用”；`/api/health` 里 `has_llm_key` 为 `false` 即表示 Key 没生效。也可以完全不建配置文件，直接设环境变量：`set ZHIPU_API_KEY=你的Key`（PowerShell 用 `$env:ZHIPU_API_KEY="..."`）后再 `python main.py`。

## 配置免费大模型

线上/本地对话默认走 `server.py` 的 `/api/chat`，转发到免费大模型：

1. 复制 `llm_config.example.json` 为 `llm_config.json`
2. 填入智谱开放平台（open.bigmodel.cn）的免费 API Key
3. `llm_config.json` 已在 `.gitignore` 中排除，不会提交到 Git（所以 GitHub 下载的副本里没有它，需要自己建）

也支持任意 OpenAI 兼容接口（`base_url` + `api_key` + `model`）；或在 Render 等托管平台用环境变量 `ZHIPU_API_KEY`（或 `LLM_BASE_URL` + `LLM_API_KEY` + `LLM_MODEL`）注入。
免 Key 的公共兜底接口（pollinations）默认**不再启用**，需要时在 `llm_config.json` 写 `"keyless": true` 或设环境变量 `LLM_KEYLESS=true`。

## 部署（Render 免费托管 · 从 GitHub 自动部署）

这是一个 Python 服务（页面 + 对话转发 + 朗读合成），不是纯静态网站。仓库已配好 Render Blueprint 与 GitHub Actions，连接一次之后**每次 push 到 `main` 都会自动重新部署**。

1. 注册 / 登录 [Render](https://dashboard.render.com)（支持 GitHub 账号直接登录，免费方案不需要付费）。
2. 打开 **New → Blueprint**，选择本仓库 `chenzhippp/Dongmenzi-English-speaking-training`。
3. Render 会读到根目录的 `render.yaml`：免费计划、新加坡节点、`pip install -r requirements.txt`、`python main.py`、健康检查 `/api/health`。
4. 在环境变量里填 `ZHIPU_API_KEY`（智谱开放平台免费 Key，只在 Render 控制台保存，不写进仓库）→ **Apply**。
5. 构建完成后得到 `https://<服务名>.onrender.com` 的地址，手机直接打开即可；`render.yaml` 里的服务名为 `dongmenzi-english`（若被占用 Render 会自动加后缀，以控制台显示为准）。
6. 之后每次 `git push` 到 `main`，Render 自动构建上线；GitHub 仓库的 **Actions** 页还会跑 CI（Python/JS 语法检查 + 启动服务冒烟测试）。

**免费实例注意点**

- Render 免费实例 **15 分钟无访问会休眠**，下次打开需要等约 30～60 秒冷启动，之后正常。
- 想让它一直醒着：到 GitHub 仓库 **Settings → Secrets and variables → Actions → Variables** 新建 `APP_URL`，值为你的 Render 地址（如 `https://dongmenzi-english.onrender.com`）。仓库自带的 `.github/workflows/keepalive.yml` 会每 10 分钟访问一次 `/api/health`（免费额度 750 小时/月，单服务全天在线约 720～744 小时，够用）。
- Render 免费版给的出口 IP 在海外，访问智谱 / edge-tts 不受影响。

**其他部署方式**

- 任意支持 Python HTTP 服务、注入 `PORT` 环境变量的平台（云服务器、Railway、Koyeb、Docker 等）均可：`pip install -r requirements.txt` 后 `python main.py`。
- 对话密钥可用环境变量注入而不用配置文件：`ZHIPU_API_KEY=...`（智谱），或 `LLM_BASE_URL` + `LLM_API_KEY` + `LLM_MODEL`（任意 OpenAI 兼容接口）；`LLM_THINKING=true` 可打开更深入但更慢的批改。
- 本地运行：复制 `llm_config.example.json` 为 `llm_config.json` 并填入 Key 即可，无需环境变量。

## 安全说明

- `server.py` 只对外提供页面与静态资源（`index.html`、`sw.js`、`manifest.webmanifest`、`assets/`、`audio/`、`sdk/` 里的图片/音频/JS）；源码、文档、配置文件、以点开头的文件与目录列表一律返回 **403**，其他人无法从网页下载 `生成解锁码.py` 里的解锁码算法或 `llm_config.json` 里的 Key。

## 说明

- 语音识别依赖浏览器 `SpeechRecognition`：Safari / Chrome / Edge 可用；微信内置浏览器不支持，请点右上角「··· → 在浏览器打开」或直接打字。
- 付费解锁码按天生成，运行 `python 生成解锁码.py` 获取当天码。
