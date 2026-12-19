# 東門子英语角 · 英语口语陪练

一个跑在手机浏览器里的英语口语陪练应用：AI 外教用英文陪你自由对话、纠正语法，并给出更自然的说法和中文对照。手机打开链接即可用，也能「添加到主屏幕」当 App 使用。

## 功能

- **AI 实时对话**：围绕 6 大话题、24 道题自由聊，每句英文附中文对照
- **语法批改**：标出每轮回答的明显错误、给出改对句子和更地道的表达（Coach's notes）
- **英文朗读**：预生成磁性男声 + 在线语音合成 + 系统朗读多级兜底
- **语音输入**：浏览器英文听写，识别结果进输入框，确认后点右侧「发送」按钮才发给老师（支持 Safari / Chrome / Edge）
- **对话记录**：保存在本机浏览器，可再听上句、慢速朗读、换话题、复制/导出
- **完全免费**：没有使用时长限制，也没有付款码、付费解锁，打开就能一直练
- **PWA**：可添加到手机主屏幕，支持离线缓存页面

## 目录结构

```
index.html                  主页面（界面 + 对话逻辑 + 语音）
server.py                   本地/线上服务端：静态页面 + /api/chat + /api/tts
main.py                     启动入口（本地会自动打开浏览器）
启动.bat / 启动.command     Windows / macOS 一键启动脚本（下载解压后双击即用）
llm_config.json             大模型配置（已内置智谱 Key，仓库里直接带着，不用自己配）
llm_config.example.json     配置模板（备用）
音频与图片资源              audio/ assets/ sdk/
build_single.py             把页面打包成单文件离线版
使用说明.md                 详细使用与部署说明
```

## 下载即用（最简单）

> 仓库里已经带好了 `llm_config.json`（智谱 Key 已填好），**不需要再自己配 Key**。

1. 打开 GitHub 仓库页面 → 绿色 **Code** 按钮 → **Download ZIP**，下载后解压到任意文件夹（路径尽量不要有空格/中文也可）。
2. **Windows**：双击解压目录里的 **`启动.bat`**（第一次会自动装依赖，需要已经装过 Python 3）。
   **macOS**：双击 **`启动.command`**（首次若提示无法打开，右键 → 打开；或在终端 `bash 启动.command`）。
3. 黑窗口会自动装依赖并启动服务，1～2 秒后浏览器自动打开 `http://127.0.0.1:3000`，直接开始练口语。
4. 使用期间不要关闭那个黑窗口，关掉窗口服务就停了；下次再用还是双击 `启动.bat`。

没装 Python 的话先去 https://www.python.org/downloads/ 装一个（安装时勾选 **Add python.exe to PATH**）。

**手动运行（备用）**

```bash
pip install -r requirements.txt
python main.py          # 然后浏览器打开 http://127.0.0.1:3000
```

> 不要直接双击 `index.html`：它是 `file://` 打开的，没有 `/api/chat` 服务，会提示“网络断开 / 模型没回话”。

**下载后运行常见问题**

| 页面提示 | 原因 | 解决 |
|---|---|---|
| 页面打不开 / 浏览器没自动弹出 | 服务还没起来，或 3000 端口被别的程序占了 | 看黑窗口里的提示；被占用时按提示设 `PORT`，或关掉占用程序 |
| “网络好像断开了 / 没有网络” | 直接双击打开了 `index.html`（`file://`），或没启动服务 | 用 `启动.bat` / `python main.py` 启动，用 `http://127.0.0.1:3000` 打开 |
| 双击 `启动.bat` 提示没检测到 Python | 电脑没装 Python 或没加 PATH | 安装 Python 3 并勾选 Add python.exe to PATH，重开窗口再双击 |
| “模型没回话 / 还没配置 Key” | `llm_config.json` 丢失或被改坏 | 确认解压目录里有 `llm_config.json`；或从仓库重新下载 |

## 下载 Windows 桌面版（推荐，不用装任何东西）

到 Releases 页面直接下载 exe，双击就能用：

**https://github.com/chenzhippp/Dongmenzi-English-speaking-training/releases/latest**

- 文件：`Dongmenzi-English-v1.0.x-win64.exe`（就是 東門子英语角.exe，约 12 MB 单文件，内置页面、音频、依赖和免费 Key；以 Release 页面实际显示的文件名为准）
- 双击运行；首次若提示「已保护你的电脑」点 **更多信息 → 仍要运行**；首次用麦克风时点 **允许**
- 需要 Windows 10 / 11（用系统自带的 Edge 或已安装的 Chrome 显示窗口），对话与朗读需要联网

## 打包成 Windows 桌面软件（可选）

除了双击 `启动.bat`，也可以把它打包成一个独立 exe：无需装 Python、没有黑窗口、双击图标直接打开软件窗口。

```bash
pip install pyinstaller
python build_desktop.py
# 产物：dist/東門子英语角.exe（约 12 MB，单文件，内置页面、音频、依赖与 Key）
```

- 桌面版启动后只在 `127.0.0.1` 随机端口开一个本地服务，并用 Edge / Chrome 的应用窗口（无地址栏）显示页面；
- 关闭窗口会自动停掉服务，不留后台；首次使用会弹窗询问麦克风权限，语音输入需要保持联网（朗读与大模型都是在线接口）；
- 未签名 exe 首次运行 Windows 可能提示「已保护你的电脑」，点「更多信息 → 仍要运行」即可。

## 配置免费大模型

线上/本地对话默认走 `server.py` 的 `/api/chat`，转发到免费大模型：

1. 直接改仓库自带的 `llm_config.json`（已填好 Key）
2. 想换成自己的 Key：到智谱开放平台（open.bigmodel.cn）申请后替换 `api_key` 即可
3. `llm_config.json` 现在随仓库一起提交，下载即带 Key

也支持任意 OpenAI 兼容接口（`base_url` + `api_key` + `model`）；或在 Render 等托管平台用环境变量 `ZHIPU_API_KEY`（或 `LLM_BASE_URL` + `LLM_API_KEY` + `LLM_MODEL`）注入。
免 Key 的公共兜底接口（pollinations）默认**不再启用**，需要时在 `llm_config.json` 写 `"keyless": true` 或设环境变量 `LLM_KEYLESS=true`。

## 部署（Render 免费托管 · 从 GitHub 自动部署）

这是一个 Python 服务（页面 + 对话转发 + 朗读合成），不是纯静态网站。仓库已配好 Render Blueprint 与 GitHub Actions，连接一次之后**每次 push 到 `main` 都会自动重新部署**。

1. 注册 / 登录 [Render](https://dashboard.render.com)（支持 GitHub 账号直接登录，免费方案不需要付费）。
2. 打开 **New → Blueprint**，选择本仓库 `chenzhippp/Dongmenzi-English-speaking-training`。
3. Render 会读到根目录的 `render.yaml`：免费计划、新加坡节点、`pip install -r requirements.txt`、`python main.py`、健康检查 `/api/health`。
4. 环境变量 `ZHIPU_API_KEY` 可以不填（程序会读取仓库自带的 `llm_config.json`）；想单独指定时再填（优先于配置文件）→ **Apply**。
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

- `server.py` 只对外提供页面与静态资源（`index.html`、`sw.js`、`manifest.webmanifest`、`assets/`、`audio/`、`sdk/` 里的图片/音频/JS）；源码、文档、配置文件、以点开头的文件与目录列表一律返回 **403**，网页上访问不到。
- 注意：`llm_config.json` 里的 Key 是写进仓库的，**能访问 GitHub 仓库的人都能看到**（仅限自用/小范围分享；若仓库公开，等于 Key 公开，建议在智谱后台给 Key 设额度上限，或换 Key 后改成只放环境变量）。

## 说明

- 语音识别依赖浏览器 `SpeechRecognition`：Safari / Chrome / Edge 可用；微信内置浏览器不支持，请点右上角「··· → 在浏览器打开」或直接打字。
- 完全免费：没有使用时长限制，没有付款码和付费解锁。
