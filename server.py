# -*- coding: utf-8 -*-
"""czp-mobile 服务端：静态页面 + /api/tts 磁性男声朗读 + /api/chat 免费大模型对话转发。

启动：python server.py（监听环境变量 PORT，默认 3000）
接口：GET  /api/tts?text=...   -> audio/mpeg（微软 Edge 神经音色 en-US-AndrewNeural，按文本缓存）
      POST /api/chat           -> JSON {ok, content, provider, model}（不消耗 WorkBuddy 积分）
      GET  /api/health         -> 查看朗读语音与当前可用的大模型通道

/api/chat 的免费大模型通道（按优先级）：
  1. 智谱 GLM-Flash（永久免费、不限量、OpenAI 兼容）
     在 czp-mobile 目录放一个 llm_config.json（会随项目一起上传/发布）：{"provider":"zhipu","api_key":"你的key"}
     或设置环境变量 ZHIPU_API_KEY=你的key（可选 "model":"glm-4-flash" 指定模型）
  2. 任意 OpenAI 兼容的免费接口：
     {"provider":"openai","base_url":"https://.../v1","api_key":"...","model":"..."}（key 可留空）
  3. 免注册免 Key 的公共接口 Pollinations（每次回复间隔约 45 秒，容易限流，仅作兜底）
环境变量 LLM_BASE_URL / LLM_API_KEY / LLM_MODEL 也会被识别，优先级最高。
"""
import asyncio
import hashlib
import json
import mimetypes
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

import edge_tts

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", "3000"))
VOICE = os.environ.get("TTS_VOICE", "en-US-AndrewNeural")
PITCH = os.environ.get("TTS_PITCH", "-5Hz")
RATE = os.environ.get("TTS_RATE", "-3%")

CACHE = {}
CACHE_ORDER = []
CACHE_LOCK = threading.Lock()
MAX_CACHE = 80
MAX_TEXT = 600

# ---------------- 免费大模型通道 ----------------
# 密钥文件（都不对外提供访问）：优先 llm_config.json，其次 .llm_config.json
LLM_CONFIG_FILES = [os.path.join(ROOT, "llm_config.json"), os.path.join(ROOT, ".llm_config.json")]
LLM_PRIVATE_FILES = {"llm_config.json", "llm_config.example.json", ".llm_config.json"}
# 静态资源白名单（见 Handler._is_hidden_path）：其余文件一律不通过网页对外提供
PUBLIC_FILES = {"index.html", "sw.js", "manifest.webmanifest", "favicon.ico"}
PUBLIC_DIRS = {"assets", "audio", "sdk"}
PUBLIC_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".svg", ".ico", ".mp3", ".wav", ".ogg", ".m4a", ".css", ".js", ".json"}
LLM_CHAT_TIMEOUT = int(os.environ.get("LLM_TIMEOUT", "75"))
LLM_MAX_BODY = 200 * 1024
ZHIPU_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
ZHIPU_MODELS = ["glm-4.7-flash", "glm-4-flash", "glm-4.5-flash"]
POLLINATIONS_URL = "https://text.pollinations.ai/openai"
POLLINATIONS_MODEL = "openai-fast"


def _load_llm_config():
    for path in LLM_CONFIG_FILES:
        try:
            with open(path, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            if isinstance(cfg, dict):
                return cfg
        except Exception:
            continue
    return {}


def llm_providers():
    """按优先级返回可用的大模型通道列表：[{name, url, key, models, extra}]"""
    cfg = _load_llm_config()
    out = []

    def add_zhipu(key, model=None):
        models = [model] if model else list(ZHIPU_MODELS)
        # GLM-4.7-Flash 默认会先「思考」再回答（实测 13 秒左右）；口语陪聊要快，默认关掉思考（约 3 秒）。
        # 想要更深入的批改：配置文件写 "thinking": true，或环境变量 LLM_THINKING=true。
        thinking = cfg.get("thinking") is True or os.environ.get("LLM_THINKING", "").strip().lower() in ("1", "true", "yes")
        extra = {} if thinking else {"thinking": {"type": "disabled"}}
        out.append({"name": "zhipu", "url": ZHIPU_URL, "key": key, "models": models, "extra": extra})

    def add_openai(name, base_url, key, model, extra=None):
        url = base_url.rstrip("/")
        if not url.endswith("/chat/completions"):
            url += "/chat/completions"
        out.append({"name": name, "url": url, "key": key, "models": [model], "extra": extra or {}})

    # 1) 环境变量指定的 OpenAI 兼容接口（最高优先级）
    env_base = os.environ.get("LLM_BASE_URL", "").strip()
    if env_base:
        add_openai("env", env_base, os.environ.get("LLM_API_KEY", "").strip(),
                   os.environ.get("LLM_MODEL", "").strip() or "glm-4-flash")

    # 2) 配置文件
    provider = str(cfg.get("provider") or "").strip().lower()
    model = str(cfg.get("model") or "").strip() or None
    key = str(cfg.get("api_key") or "").strip()
    if provider in ("zhipu", "bigmodel", "glm") and key:
        add_zhipu(key, model)
    elif provider in ("openai", "generic", "custom") and cfg.get("base_url"):
        add_openai("custom", str(cfg["base_url"]), key, model or "glm-4-flash")

    # 3) 智谱环境变量
    if os.environ.get("ZHIPU_API_KEY", "").strip() and not any(p["name"] == "zhipu" for p in out):
        add_zhipu(os.environ["ZHIPU_API_KEY"].strip(), model)

    # 4) 兜底：免 Key 公共接口（默认不启用！实测很慢且常限流；配置写 "keyless": true 或环境变量 LLM_KEYLESS=true 才加）
    keyless_on = cfg.get("keyless") is True or os.environ.get("LLM_KEYLESS", "").strip().lower() in ("1", "true", "yes")
    if keyless_on:
        out.append({"name": "pollinations", "url": POLLINATIONS_URL, "key": "",
                    "models": [POLLINATIONS_MODEL]})
    return out


def _post_json(url, key, payload, timeout):
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", "replace")
    return json.loads(raw)


def _extract_content(data):
    try:
        msg = data["choices"][0]["message"]
    except Exception:
        return ""
    content = msg.get("content")
    if isinstance(content, list):  # 少数接口返回分段
        content = "".join(x.get("text", "") for x in content if isinstance(x, dict))
    return str(content or "").strip()


def chat_completion(messages, temperature=0.7):
    """依次尝试免费通道；成功返回 {ok,content,provider,model}，全失败抛 RuntimeError(code, msg)。"""
    providers = llm_providers()
    if not providers:
        raise _LLMError("no_key", "还没配置大模型 Key：把 llm_config.example.json 复制为 llm_config.json 并填入智谱免费 Key，或设置环境变量 ZHIPU_API_KEY")
    last = None
    for p in providers:
        for model in p["models"]:
            payload = {"model": model, "messages": messages, "temperature": temperature, "stream": False}
            payload.update(p.get("extra") or {})
            t0 = time.time()
            try:
                data = _post_json(p["url"], p["key"], payload, LLM_CHAT_TIMEOUT)
                content = _extract_content(data)
                if not content:
                    last = _LLMError("empty_reply", "模型返回了空内容")
                    continue
                sys.stdout.write("[czp] chat ok provider=%s model=%s %.1fs\n" % (p["name"], model, time.time() - t0))
                sys.stdout.flush()
                return {"ok": True, "content": content, "provider": p["name"], "model": model}
            except urllib.error.HTTPError as e:
                detail = ""
                try:
                    detail = e.read().decode("utf-8", "ignore")[:300]
                except Exception:
                    pass
                sys.stdout.write("[czp] chat fail provider=%s model=%s http=%s %s\n" % (p["name"], model, e.code, detail))
                sys.stdout.flush()
                if p["name"] == "pollinations":
                    # 公共免 Key 接口：限流/共享池打满都会报 4xx/5xx，统一按「忙」处理
                    last = _LLMError("rate_limit" if e.code in (402, 429) else "upstream",
                                     "免费模型这会儿有点忙" if e.code in (402, 429) else "免费模型暂时没回话")
                    continue
                if e.code in (402, 429):
                    last = _LLMError("rate_limit", "免费模型限流或额度受限")
                    if p["name"] == "zhipu":
                        continue  # 智谱免费模型偶发「访问量过大」(1305)，换下一个候选模型试
                elif e.code in (401, 403):
                    last = _LLMError("auth", "大模型 Key 无效或没开通该模型")
                elif e.code == 400 and ("model" in detail.lower() or "模型" in detail):
                    last = _LLMError("bad_model", "模型名不可用")
                    continue  # 换下一个候选模型
                else:
                    last = _LLMError("upstream", "大模型接口返回错误 %s" % e.code)
            except Exception as e:
                sys.stdout.write("[czp] chat fail provider=%s model=%s %s: %s\n" % (p["name"], model, type(e).__name__, str(e)[:160]))
                sys.stdout.flush()
                last = _LLMError("network", "连不上大模型服务")
    raise last or _LLMError("upstream", "大模型暂时没有回应")


class _LLMError(RuntimeError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def clean_text(t):
    t = re.sub(r"[*_`#>~]", "", t or "")
    t = re.sub(r"\s+", " ", t).strip()
    return t[:MAX_TEXT]


async def _synth(text):
    comm = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH)
    parts = []
    async for chunk in comm.stream():
        if chunk.get("type") == "audio" and chunk.get("data"):
            parts.append(chunk["data"])
    return b"".join(parts)


def synth(text):
    key = hashlib.sha1((VOICE + "|" + PITCH + "|" + RATE + "|" + text).encode("utf-8")).hexdigest()
    with CACHE_LOCK:
        hit = CACHE.get(key)
    if hit:
        return hit
    data = asyncio.run(asyncio.wait_for(_synth(text), timeout=15))
    if not data:
        raise RuntimeError("empty audio")
    with CACHE_LOCK:
        if key not in CACHE:
            CACHE[key] = data
            CACHE_ORDER.append(key)
            while len(CACHE_ORDER) > MAX_CACHE:
                old = CACHE_ORDER.pop(0)
                CACHE.pop(old, None)
    return data


mimetypes.add_type("application/manifest+json", ".webmanifest")
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("audio/mpeg", ".mp3")
mimetypes.add_type("image/png", ".png")
mimetypes.add_type("image/jpeg", ".jpg")


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def log_message(self, fmt, *args):
        sys.stdout.write("[czp] " + fmt % args + "\n")

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()

    @staticmethod
    def _is_hidden_path(path):
        """静态文件白名单：只对外提供页面和静态资源。

        源码/脚本/文档/配置（如 server.py、生成解锁码.py、README.md、llm_config.json）、
        以点开头的文件以及目录列表一律 403，防止别人从网页直接下载解锁码算法或密钥。
        """
        p = unquote((path or "").split("?")[0]).split("#")[0]
        if "\x00" in p or "\\" in p:
            return True
        segs = [s for s in p.split("/") if s]
        if not segs:
            return False  # 根路径 → index.html
        if any(s.startswith(".") or s == ".." for s in segs):
            return True
        if len(segs) == 1:
            return segs[0] not in PUBLIC_FILES
        if segs[0] in PUBLIC_DIRS:
            ext = os.path.splitext(segs[-1])[1].lower()
            return ext not in PUBLIC_EXTS
        return True

    def do_HEAD(self):
        if self._is_hidden_path(self.path):
            self.send_response(403)
            self.end_headers()
            return
        return super().do_HEAD()

    def _handle_chat(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except Exception:
            length = 0
        if length <= 0 or length > LLM_MAX_BODY:
            return self._json(400, {"ok": False, "code": "bad_request", "error": "请求内容为空或过长"})
        try:
            body = json.loads(self.rfile.read(length).decode("utf-8", "replace"))
        except Exception:
            return self._json(400, {"ok": False, "code": "bad_request", "error": "请求不是合法 JSON"})
        messages = body.get("messages")
        if not isinstance(messages, list) or not messages:
            return self._json(400, {"ok": False, "code": "bad_request", "error": "缺少 messages"})
        clean = []
        for m in messages[-24:]:
            if isinstance(m, dict) and m.get("role") in ("system", "user", "assistant"):
                clean.append({"role": m["role"], "content": str(m.get("content") or "")[:12000]})
        if not clean:
            return self._json(400, {"ok": False, "code": "bad_request", "error": "messages 格式不对"})
        try:
            temperature = float(body.get("temperature", 0.7))
        except Exception:
            temperature = 0.7
        temperature = max(0.0, min(1.2, temperature))
        try:
            result = chat_completion(clean, temperature)
            return self._json(200, result)
        except _LLMError as e:
            code = 429 if e.code == "rate_limit" else (
                503 if e.code in ("no_key", "no_provider", "network", "upstream", "empty_reply") else 502)
            return self._json(code, {"ok": False, "code": e.code, "error": e.message})
        except Exception as e:
            self.log_message("chat error: %s", str(e)[:160])
            return self._json(500, {"ok": False, "code": "internal", "error": "免费模型转发失败"})

    def _json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:
            pass

    def _handle_tts(self, qs):
        text = clean_text((qs.get("text") or [""])[0])
        if not text:
            return self._json(400, {"error": "missing text"})
        try:
            data = synth(text)
        except Exception as e:  # 上游超时/不可达 → 502，前端会自动回退到别的音源
            self.log_message("tts error: %s", str(e)[:160])
            return self._json(502, {"error": str(e)[:120]})
        self.send_response(200)
        self.send_header("Content-Type", "audio/mpeg")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "public, max-age=86400")
        self.end_headers()
        try:
            self.wfile.write(data)
        except Exception:
            pass

    def do_POST(self):
        u = urlparse(self.path)
        if u.path == "/api/chat":
            return self._handle_chat()
        return self._json(404, {"ok": False, "code": "not_found", "error": "没有这个接口"})

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/api/tts":
            return self._handle_tts(parse_qs(u.query))
        if u.path == "/api/health":
            with CACHE_LOCK:
                n = len(CACHE)
            providers = []
            for p in llm_providers():
                providers.append({"name": p["name"], "models": p["models"], "has_key": bool(p.get("key"))})
            return self._json(200, {"ok": True, "voice": VOICE, "pitch": PITCH, "rate": RATE, "cache": n,
                                    "has_llm_key": any(p["has_key"] for p in providers),
                                    "llm": providers})
        if self._is_hidden_path(u.path):
            return self._json(403, {"error": "forbidden"})
        if u.path in ("", "/"):
            self.path = "/index.html"
        return super().do_GET()


def main():
    if not os.path.exists(os.path.join(ROOT, "index.html")):
        sys.exit("index.html not found in " + ROOT)
    ThreadingHTTPServer.allow_reuse_address = True
    httpd = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    sys.stdout.write("czp-mobile server on 0.0.0.0:%d voice=%s pitch=%s rate=%s\n" % (PORT, VOICE, PITCH, RATE))
    if not any(p.get("key") for p in llm_providers()):
        sys.stdout.write("[czp] 提示：还没配置大模型 Key，AI 对话不可用。\n"
                         "[czp] 请把 llm_config.example.json 复制为 llm_config.json 并填入智谱免费 Key（open.bigmodel.cn），\n"
                         "[czp] 或设置环境变量 ZHIPU_API_KEY，然后重启服务。\n")
    sys.stdout.flush()
    httpd.serve_forever()


if __name__ == "__main__":
    main()
