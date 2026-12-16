"""Opt-in Cloudflare connector and loopback inference gateway. Python 3.12+."""
import argparse
import base64
import asyncio
import contextlib
import getpass
import hashlib
import hmac
import http.client
import ipaddress
import socket
import json
import logging
import signal
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parent
CACHE = Path.home() / ".basalt-share"
STATE = CACHE / hashlib.sha256(os.fsencode(ROOT)).hexdigest()[:20]
GATEWAY = "http://127.0.0.1:18088"
VERSION = "2026.12.0"
DIGESTS = {
    "cloudflared-linux-amd64": "55a73f40dfac9bee4a3bde83d8e8ff9364ba35816c4921adca949dc4fb9ba3ef",
    "cloudflared-windows-amd64.exe": "d0e5ea55d46d0d28e5b55029f5a960b08751594634eb75e43652aeeb0082bcba",
}
ROUTES = {"/v1/models": "GET", "/v1/chat/completions": "POST",
          "/v1/messages": "POST", "/v1/responses": "POST"}
MAX_BODY = 16 * 1024 * 1024
HEARTBEAT = 15


def dependencies():
    # Keep the optional HTTP stack out of Basalt's environment.
    target = CACHE / f"http-3.14.5-{sys.implementation.cache_tag}-{sys.platform}"
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            env = dict(os.environ, PIP_CONFIG_FILE=os.devnull)
            for name in ("BASALT_SHARE_KEY", "BASALT_LOCAL_KEY", "TUNNEL_TOKEN"):
                env.pop(name, None)
            subprocess.run([sys.executable, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check",
                            "--no-input", "install", "--only-binary=:all:", "--target",
                            tmp, "aiohttp==3.14.5"], check=True, env=env)
            if not target.exists():
                Path(tmp).rename(target)
    sys.path.insert(0, str(target))


def curl():
    return str(Path(os.environ["SystemRoot"]) / "System32/curl.exe") if os.name == "nt" else "/usr/bin/curl"


def connector():
    asset = "cloudflared-windows-amd64.exe" if os.name == "nt" else "cloudflared-linux-amd64"
    path = CACHE / (VERSION + "-" + asset)

    def verified(file):
        with file.open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest() == DIGESTS[asset]

    if not path.is_file() or not verified(path):
        print("Dang tai cloudflared", VERSION, flush=True)
        url = f"https://github.com/cloudflare/cloudflared/releases/download/{VERSION}/{asset}"
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            part = Path(tmp) / asset
            subprocess.run([curl(), "-q", "--proto", "=https", "-fsSL", "--connect-timeout", "15",
                            "--max-time", "180", "--retry", "2", "-o", str(part), url], check=True)
            if not verified(part):
                raise RuntimeError("Sai SHA-256 cua cloudflared.")
            part.chmod(0o700)
            part.replace(path)
    return path


def local_settings():
    settings = {}
    if os.name == "nt":
        for name in ("Start-Qwen4.bat", "run_qwen.bat"):
            path = ROOT / name
            if path.is_file():
                settings = dict(re.findall(r'(?im)^\s*set\s+"(MY_API_KEY|PORT)=([^"\r\n]*)"',
                                           path.read_text(encoding="utf-8-sig")))
                break
    key = os.getenv("BASALT_LOCAL_KEY") or settings.get("MY_API_KEY", "")
    port = int(os.getenv("BASALT_LOCAL_PORT") or settings.get("PORT", "8080"))
    if not key or key == "CHANGE-ME-BEFORE-LAN-USE" or not 0 < port < 65536 or port == 18088:
        raise RuntimeError("Kiem tra API key va cong Basalt. Khong dung key mau hoac cong 18088.")
    return port, key


class ServerOffline(RuntimeError):
    pass


class ServerStarting(RuntimeError):
    pass


@contextlib.contextmanager
def local_server(port, key, start):
    try:
        check_server(port, key)
    except ServerOffline:
        if not start:
            raise
    else:
        yield
        return

    if os.name == "nt":
        launcher = next((ROOT / name for name in ("Start-Qwen4.bat", "run_qwen.bat")
                         if (ROOT / name).is_file()), None)
        if not launcher:
            raise RuntimeError("Khong tim thay Start-Qwen4.bat. Hay chay install.bat.")
        command = [str(Path(os.environ["SystemRoot"]) / "System32/cmd.exe"),
                   "/d", "/c", ".\\" + launcher.name]
        options = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    else:
        launcher = ROOT / "start_qwen4.sh"
        if not launcher.is_file():
            launcher = ROOT / "ubuntu/start_qwen4.sh"
        if not launcher.is_file():
            raise RuntimeError("Khong tim thay start_qwen4.sh trong thu muc cai dat.")
        command = ["bash", str(launcher)]
        options = {"start_new_session": True}
    env = os.environ.copy()
    for name in ("TUNNEL_TOKEN", "BASALT_SHARE_KEY"):
        env.pop(name, None)
    env["PORT"] = str(port)
    print(f"Dang khoi dong Basalt tren cong {port}...", flush=True)
    child = subprocess.Popen(command, cwd=ROOT, env=env, stdin=subprocess.DEVNULL, **options)
    try:
        deadline = time.monotonic() + 300
        while True:
            if child.poll() is not None:
                raise RuntimeError(f"Basalt da thoat (ma {child.returncode}). Xem log phia tren.")
            try:
                check_server(port, key)
                break
            except (ServerOffline, ServerStarting) as exc:
                if time.monotonic() >= deadline:
                    raise RuntimeError(f"Basalt chua san sang sau 300 giay. {exc}") from exc
                time.sleep(1)
        yield
    finally:
        if child.poll() is None and os.name == "nt":
            # The batch launcher owns the server and its engine subprocesses.
            taskkill = Path(os.environ["SystemRoot"]) / "System32/taskkill.exe"
            result = subprocess.run([str(taskkill), "/PID", str(child.pid), "/T", "/F"],
                                    stdout=subprocess.DEVNULL)
            if result.returncode and child.poll() is None:
                print("Khong dung duoc Basalt. Kiem tra Task Manager.", file=sys.stderr)
            else:
                child.wait(timeout=10)
        elif child.poll() is None:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(child.pid, signal.SIGTERM)
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(child.pid, signal.SIGKILL)
                child.wait()


def check_server(port, key):
    url = f"http://127.0.0.1:{port}/v1/models"
    try:
        _probe_server(port, key)
    except ConnectionRefusedError as exc:
        start = "Start-Qwen4.bat" if os.name == "nt" else "bash start_qwen4.sh"
        raise ServerOffline(
            f"Basalt tu choi ket noi tai {url}. Chay {start} trong cua so khac, "
            "doi server san sang va giu cua so do mo. Neu dung cong khac, dat BASALT_LOCAL_PORT."
        ) from exc
    except (OSError, http.client.HTTPException, ValueError) as exc:
        raise RuntimeError(f"Khong doc duoc phan hoi Basalt tai {url} ({type(exc).__name__}).") from exc


def _probe_server(port, key):
    for auth, expected in (({}, (401, 403)), ({"Authorization": "Bearer " + key}, (200,))):
        with contextlib.closing(http.client.HTTPConnection("127.0.0.1", port, timeout=8)) as conn:
            conn.request("GET", "/v1/models", headers=auth)
            res = conn.getresponse()
            if res.status not in expected:
                if res.status == 503:
                    raise ServerStarting("Basalt tra ve HTTP 503.")
                if auth and res.status in (401, 403):
                    raise RuntimeError("Basalt tu choi API key noi bo.")
                if not auth and res.status == 200:
                    raise RuntimeError("Can bat xac thuc API key tren Basalt.")
                raise RuntimeError(f"Basalt cong {port} tra ve HTTP {res.status} tai /v1/models.")
            if auth and not json.loads(res.read()).get("data"):
                raise ServerStarting("Basalt chua co model.")


def external_media(obj):
    if isinstance(obj, list):
        return any(map(external_media, obj))
    if not isinstance(obj, dict):
        return False
    if "source" in obj and obj.get("type") in ("image", "video", "document"):
        source = obj["source"]
        if not isinstance(source, dict) or source.get("type") != "base64":
            return True
    for field, value in obj.items():
        if field in ("url", "image_url", "video_url", "file_url", "audio_url") and isinstance(value, str):
            if not value.startswith("data:"):
                return True
        if (field in ("file_id", "file_path") and isinstance(value, str)) or external_media(value):
            return True
    return False


class Gateway:
    def __init__(self, session, port, local_key, public_key, mode):
        self.session = session
        self.port = port
        self.origin = f"http://127.0.0.1:{port}"
        self.local_key = local_key
        self.key = public_key
        self.mode = mode
        self.probe = secrets.token_hex(16)
        self.active = 0
        self.allowed = 60
        self.reset = time.monotonic() + 60

    async def handle(self, request):
        from aiohttp import web
        path = request.raw_path
        if ROUTES.get(path) != request.method:
            return web.Response(status=404)
        auth = request.headers.getall("Authorization", [])
        keys = request.headers.getall("x-api-key", [])
        if not ((not keys and len(auth) == 1 and
                 hmac.compare_digest(auth[0].encode(), b"Bearer " + self.key.encode())) or
                (not auth and len(keys) == 1 and hmac.compare_digest(keys[0].encode(), self.key.encode()))):
            return web.Response(status=401, headers={"X-Basalt-Probe": self.probe, "Cache-Control": "no-store"})
        if time.monotonic() >= self.reset:
            self.allowed, self.reset = 60, time.monotonic() + 60
        if self.active >= 2 or not self.allowed:
            return web.Response(status=429, headers={"Retry-After": "10"})
        self.allowed -= 1
        self.active += 1
        try:
            return await self.forward(request, path)
        finally:
            self.active -= 1

    async def forward(self, request, path):
        import aiohttp
        from aiohttp import web
        body = None
        streaming = False
        if request.method == "POST":
            if request.content_type != "application/json" or "Content-Encoding" in request.headers:
                return web.Response(status=415)
            try:
                async with asyncio.timeout(30):
                    body = await request.read()
                obj = json.loads(body.decode("utf-8"))
                if not isinstance(obj, dict) or type(obj.get("stream", False)) is not bool or external_media(obj):
                    raise ValueError()
            except (ValueError, RecursionError, TimeoutError):
                return web.json_response({"error": {"message": "Invalid JSON or external media. Use inline data."}}, status=400)
            streaming = obj.get("stream", False)
            if streaming and self.mode == "quick":
                return web.json_response({"error": {"message": "Quick Tunnel requires stream=false. Use Named Tunnel for SSE."}}, status=400)
        headers = {"Authorization": "Bearer " + self.local_key, "Content-Type": "application/json"}
        if path == "/v1/messages":
            headers["anthropic-version"] = request.headers.get("anthropic-version", "2023-06-01")
        response = None
        upstream = None
        pending = asyncio.ensure_future(self.session.request(
            request.method, self.origin + path, data=body, headers=headers, allow_redirects=False))
        try:
            if streaming:
                while not (await asyncio.wait({pending}, timeout=HEARTBEAT))[0]:
                    if response is None:
                        response = await self.start_events(request)
                    await response.write(b": waiting\n\n")
            upstream = await pending
            if upstream.status >= 300:
                code = upstream.status if upstream.status >= 400 else 502
                if response is not None:
                    return await self.event_error(response, code)
                return web.json_response({"error": {"message": "Basalt rejected the request."}}, status=code)
            if upstream.content_type == "text/event-stream" and streaming:
                if response is None:
                    response = await self.start_events(request)
                return await self.events(response, upstream)
            if response is not None:
                return await self.event_error(response, 502)
            if upstream.content_type != "application/json":
                return web.Response(status=502)
            return web.Response(body=await upstream.read(), content_type="application/json",
                                headers={"Cache-Control": "no-store"})
        except (aiohttp.ClientError, TimeoutError, OSError, ValueError):
            if response is not None:
                return await self.event_error(response, 502)
            return web.json_response({"error": {"message": "Basalt unavailable."}}, status=502)
        finally:
            if upstream is not None:
                upstream.close()
            else:
                pending.cancel()
                with contextlib.suppress(asyncio.CancelledError, Exception):
                    (await pending).close()

    @staticmethod
    async def event_error(response, status):
        error = json.dumps({"error": {"message": f"Basalt HTTP {status}"}})
        with contextlib.suppress(OSError, RuntimeError):
            await response.write(f"event: error\ndata: {error}\n\n".encode())
            await response.write_eof()
        return response

    @staticmethod
    async def start_events(request):
        from aiohttp import web
        response = web.StreamResponse(headers={"Content-Type": "text/event-stream",
                                              "Cache-Control": "no-store, no-transform"})
        await response.prepare(request)
        return response

    async def events(self, response, upstream):
        # Never insert a heartbeat inside a partial event.
        boundary = True
        while True:
            try:
                async with asyncio.timeout(HEARTBEAT):
                    line = await upstream.content.readline()
            except TimeoutError:
                if boundary:
                    await response.write(b": keep-alive\n\n")
                continue
            if not line:
                break
            await response.write(line)
            boundary = line in (b"\n", b"\r\n")
        await response.write_eof()
        return response


def hostname(value):
    name = value.strip().lower()
    if len(name) > 253 or "." not in name or not name.split(".")[-1].isalpha() or any(
            not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in name.split(".")):
        raise ValueError("Nhap hostname, vi du ai.example.com (khong co https:// hoac /v1).")
    return name


def tunnel_command(binary, mode, token, config):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(
        ("BASALT_", "TUNNEL_", "API_KEY", "MY_API_KEY", "ASK_KEY", "CLOUDFLARE_"))}
    args = [str(binary), "tunnel", "--no-autoupdate", "--config", str(config),
            "--metrics", "127.0.0.1:0"]
    if mode == "quick":
        args += ["--url", GATEWAY]
    else:
        args.append("run")
        env["TUNNEL_TOKEN"] = token
    return args, env


async def read_connector(proc, urls):
    # Connector output may contain credentials. Never echo it or write it to a log.
    async for line in proc.stdout:
        match = re.search(rb"https://[a-z0-9-]+\.trycloudflare\.com\b", line)
        if match and not urls.done():
            urls.set_result(match[0].decode())


async def verify_route(url, probe):
    # Use the same system trust store as the installer. Do not send keys or follow redirects.
    proc = await asyncio.create_subprocess_exec(
        curl(), "-q", "--proto", "=https", "-s", "--max-time", "5", "-D", "-", "-o", os.devnull,
        "-w", "%{http_code}", url + "/models", stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    headers, _ = await proc.communicate()
    if proc.returncode:
        return False
    if headers.endswith(b"401") and b"x-basalt-probe: " + probe.encode() in headers.lower().splitlines():
        return True
    if headers.endswith((b"200", b"401")):
        raise RuntimeError("URL tro sai dich vu. Chi tro tunnel den " + GATEWAY)
    return False


def read_controls(queue, loop):
    while True:
        line = os.read(sys.stdin.fileno(), 1024)
        if not line or loop.is_closed():
            return
        loop.call_soon_threadsafe(queue.put_nowait, line.decode(errors="ignore").strip().lower())


def ssh_session():
    return sys.platform.startswith("linux") and any(
        os.getenv(name) for name in ("SSH_CONNECTION", "SSH_CLIENT", "SSH_TTY")
    )


def send_osc52(value):
    # Only write to the active SSH terminal, never a pipe, log, or server clipboard.
    if not (sys.stdin.isatty() and sys.stdout.isatty()) or os.getenv("TERM") == "dumb":
        print("OSC 52 can terminal SSH tuong tac. Thu ssh -t trong Windows Terminal.", flush=True)
        return
    if os.getenv("TMUX") or os.getenv("STY"):
        print("Hay thu SSH truc tiep ngoai tmux/screen de dung OSC 52.", flush=True)
        return
    payload = base64.b64encode(value.encode("utf-8")).decode("ascii")
    sys.stdout.write(f"\033]52;c;{payload}\007")
    sys.stdout.flush()
    print("Da gui OSC 52. Terminal khong xac nhan ket qua. Hay kiem tra khi dan.", flush=True)


def clipboard_commands():
    if os.name == "nt":
        return [[str(Path(os.environ["SystemRoot"]) / "System32/clip.exe")]]
    commands = []
    if os.getenv("WAYLAND_DISPLAY"):
        commands.append(["wl-copy", "--type", "text/plain;charset=utf-8"])
    if os.getenv("DISPLAY"):
        commands.extend([["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]])
    return commands


def copy_clipboard(value, *, diagnostic=False):
    commands = clipboard_commands()
    if not commands:
        print("Khong co DISPLAY hoac WAYLAND_DISPLAY. Chay trong Terminal cua Ubuntu Desktop.", flush=True)
    for cmd in commands:
        name = Path(cmd[0]).name
        if not shutil.which(cmd[0]):
            print(f"{name}: khong tim thay trong PATH.", flush=True)
            continue
        try:
            # Clipboard owners can stay alive after the parent exits. Avoid PIPE for their output.
            with (tempfile.TemporaryFile() if diagnostic else contextlib.nullcontext(subprocess.DEVNULL)) as errors:
                result = subprocess.run(cmd, input=value.encode("ascii" if os.name == "nt" else "utf-8"),
                                        timeout=5, stdout=subprocess.DEVNULL, stderr=errors)
                if result.returncode == 0:
                    if diagnostic:
                        print(f"{name}: OK. Thu dan vao trinh soan thao van ban.")
                    return True
                print(f"{name}: ma loi {result.returncode}.", flush=True)
                if diagnostic:
                    errors.seek(0)
                    print(errors.read(512).decode(errors="replace").strip())
        except subprocess.TimeoutExpired:
            print(f"{name}: qua thoi gian cho 5 giay.", flush=True)
        except (OSError, UnicodeEncodeError) as exc:
            print(f"{name}: {type(exc).__name__}.", flush=True)
    return False


def clipboard_check():
    flags = ("DISPLAY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR", "SSH_CONNECTION", "SUDO_USER")
    print(" ".join(f"{name}={int(bool(os.getenv(name)))}" for name in flags))
    if ssh_session():
        print("SSH: thu dan vao Notepad tren Windows. Ket qua mong doi: Basalt-clipboard-test")
        return send_osc52("Basalt-clipboard-test")
    if os.getenv("SUDO_USER"):
        print("Thu chay lai khong dung sudo trong phien dang nhap do hoa.")
    if not copy_clipboard("Basalt-clipboard-test", diagnostic=True):
        raise RuntimeError("Khong ghi duoc clipboard. Kiem tra phien dang nhap va loi phia tren.")


def lan_addresses():
    addresses = set()
    if sys.platform.startswith("linux"):
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            addresses.update(subprocess.check_output(["hostname", "-I"], timeout=3,
                             stderr=subprocess.DEVNULL, text=True).split())
    if not addresses:
        with contextlib.suppress(OSError):
            addresses.update(socket.gethostbyname_ex(socket.gethostname())[2])
    networks = [ipaddress.ip_network(cidr) for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]
    return sorted(addr for addr in addresses if any(ipaddress.ip_address(addr) in net for net in networks))


def handle_shortcut(action, gateway, url):
    if ssh_session() and action in ("", "a", "c"):
        value = {"": gateway.key, "a": gateway.local_key, "c": url}[action]
        return send_osc52(value)
    if action == "c":
        print("Da copy URL." if copy_clipboard(url) else url, flush=True)
    elif action == "r":
        try:
            rotate_key(gateway)
        except OSError:
            print("Khong ghi duoc key. Giu nguyen key cu.")
            return
        print("Da doi Internet API key. Nhan Enter de copy.", flush=True)
    elif sys.stdin.isatty() and sys.stdout.isatty():
        if action == "":
            print("Da copy Internet API key." if copy_clipboard(gateway.key) else
                  "Khong copy duoc. Nhan K va Enter de xem Internet API key.", flush=True)
        elif action == "a":
            if copy_clipboard(gateway.local_key):
                print("Da copy Admin API key. Chi dung cho Basalt UI noi bo.", flush=True)
            elif os.name == "nt":
                print("Khong copy duoc Admin API key. Kiem tra clipboard Windows.", flush=True)
            else:
                print("Khong copy duoc Admin API key. Thu: bash export_url.sh clipboard-check", flush=True)
        elif action == "k":
            print("Internet API key:", gateway.key, flush=True)
        elif action == "l":
            print("Basalt UI (may nay):", gateway.origin, flush=True)
            addresses = lan_addresses()
            for addr in addresses:
                print(f"Basalt UI (LAN): http://{addr}:{gateway.port}", flush=True)
            if not addresses:
                print("Khong tim thay IPv4 LAN. Kiem tra ipconfig hoac ip addr.", flush=True)


def show_connection(mode, url, key):
    print(f"Base URL: {url}", flush=True)
    if ssh_session():
        print("SSH: Enter, A va C gui du lieu toi clipboard terminal qua OSC 52. Tranh ghi log phien.")
    elif mode == "quick" and sys.platform.startswith("linux") and sys.stdin.isatty() and sys.stdout.isatty():
        if not os.getenv("BASALT_SHARE_KEY") and not saved_key():
            print("Internet API key:", key)
    print("Enter: copy Internet API key | A: copy Admin API key | C: copy URL\n"
          "L: xem dia chi Basalt UI | K: xem Internet key | R: doi Internet key | S: dung\n"
          "Nhan Enter sau moi chu cai.", flush=True)


PANEL = "http://127.0.0.1:18089"


def saved_key():
    try:
        return (STATE / "internet.key").read_text(encoding="ascii").strip()
    except FileNotFoundError:
        return ""


def set_key(gateway, value, keep):
    if os.getenv("BASALT_SHARE_KEY"):
        raise ValueError("Key managed by BASALT_SHARE_KEY")
    path = STATE / "internet.key"
    if keep:
        STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=STATE, delete=False) as tmp:
            temp = Path(tmp.name)
        try:
            temp.write_bytes(value.encode("ascii"))
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)
    else:
        path.unlink(missing_ok=True)
    gateway.key = value


def rotate_key(gateway):
    value = secrets.token_urlsafe(32)
    if os.getenv("BASALT_SHARE_KEY"):
        gateway.key = value
    else:
        set_key(gateway, value, bool(saved_key()))


def panel_app(gateway, token):
    from aiohttp import web, ClientError
    app = web.Application(client_max_size=1024)
    page = (ROOT / "control_panel.html").read_text(encoding="utf-8")
    headers = {"Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
               "Content-Security-Policy": "default-src 'none'; script-src 'unsafe-inline'; "
               "style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"}

    async def dispatch(request):
        if request.host != PANEL.split("//")[1]:
            raise web.HTTPForbidden()
        if request.method == "GET":
            return web.Response(text=page, content_type="text/html", headers=headers)
        if (request.headers.get("Origin") != PANEL or
                not hmac.compare_digest(request.headers.get("Authorization", "").encode(),
                                        ("Bearer " + token).encode())):
            raise web.HTTPForbidden()
        action = request.match_info["action"]
        def reply(data):
            return web.json_response(data, headers=headers)
        if action == "admin":
            return reply(gateway.local_key)
        if action == "key":
            return reply(gateway.key)
        if action == "stop":
            (STATE / "stop").touch()
            return reply(True)
        external = bool(os.getenv("BASALT_SHARE_KEY"))
        if action in ("save", "forget", "rotate"):
            if external:
                raise web.HTTPConflict()
            if action == "rotate":
                rotate_key(gateway)
            else:
                set_key(gateway, gateway.key, action == "save")
            return reply(True)
        if action != "status":
            raise web.HTTPNotFound()
        models = []
        try:
            async with gateway.session.get(gateway.origin + "/v1/models", allow_redirects=False,
                    headers={"Authorization": "Bearer " + gateway.local_key}, timeout=4) as response:
                if response.status == 200:
                    result = await response.json(content_type=None)
                    models = [item["id"] for item in result.get("data", [])
                              if isinstance(item, dict) and isinstance(item.get("id"), str)]
        except (ClientError, TimeoutError, ValueError, TypeError, AttributeError):
            pass
        return reply(dict(models=models, mode=gateway.mode, url=gateway.public_url,
                          admin=gateway.origin, external=external, saved=not external and bool(saved_key())))

    app.router.add_get("/", dispatch, allow_head=False)
    app.router.add_post("/panel/{action}", dispatch)
    return app


@contextlib.asynccontextmanager
async def control_panel(gateway):
    from aiohttp import web
    runner = None
    gateway.panel_link = ""
    gateway.public_url = ""
    try:
        if sys.stdout.isatty() and sys.stdin.isatty():
            token = secrets.token_urlsafe(32)
            try:
                runner = web.AppRunner(panel_app(gateway, token), access_log=None, shutdown_timeout=1)
                await runner.setup()
                await web.TCPSite(runner, "127.0.0.1", 18089).start()
                gateway.panel_link = PANEL + "/#" + token
            except (OSError, UnicodeError):
                print("Control Panel khong kha dung. Kiem tra control_panel.html va cong 18089.")
        yield
    finally:
        if runner:
            await runner.cleanup()


async def serve(mode, host, token, port, key, share_key, binary):
    from aiohttp import ClientSession, ClientTimeout, DummyCookieJar, web
    logging.getLogger("aiohttp.server").disabled = True
    async with ClientSession(timeout=ClientTimeout(total=None, sock_connect=8, sock_read=1800),
                             cookie_jar=DummyCookieJar(), read_bufsize=MAX_BODY) as session:
        gateway = Gateway(session, port, key, share_key, mode)
        app = web.Application(client_max_size=MAX_BODY + 1)
        app.router.add_route("*", "/{rest:.*}", gateway.handle)
        runner = web.AppRunner(app, access_log=None, auto_decompress=False, handler_cancellation=True,
                               shutdown_timeout=2, keepalive_timeout=10)
        await runner.setup()
        try:
            await web.TCPSite(runner, "127.0.0.1", 18088).start()
            async with control_panel(gateway):
                await tunnel(gateway, binary, host, token)
        finally:
            await runner.cleanup()


async def tunnel(gateway, binary, host, token):
    STATE.mkdir(mode=0o700, exist_ok=True)
    stop = STATE / "stop"
    status = STATE / "status"
    stop.unlink(missing_ok=True)
    status.unlink(missing_ok=True)
    config = STATE / "connector.yml"
    config.write_text("no-autoupdate: true\n")
    args, env = tunnel_command(binary, gateway.mode, token, config)
    proc = await asyncio.create_subprocess_exec(*args, env=env, stdin=subprocess.DEVNULL,
                                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    loop = asyncio.get_running_loop()
    urls = loop.create_future()
    reader = asyncio.create_task(read_connector(proc, urls))
    controls = asyncio.Queue()
    ready = None
    url = "https://" + host + "/v1" if host else ""
    try:
        print("Dang kiem tra ket noi Cloudflare...", flush=True)
        deadline = loop.time() + 100
        status.write_text("Dang ket noi")
        touched = loop.time()
        while not stop.exists():
            if loop.time() - touched >= 5:
                status.touch()
                touched = loop.time()
            if proc.returncode is not None:
                raise RuntimeError(f"cloudflared da dung ({proc.returncode}). Kiem tra mang, cau hinh va token.")
            if not url and urls.done():
                url = urls.result() + "/v1"
            if not ready:
                if loop.time() >= deadline:
                    raise RuntimeError("Khong xac minh duoc URL. Kiem tra DNS, token va dich vu " + GATEWAY)
                if url and await verify_route(url, gateway.probe):
                    ready = True
                    gateway.public_url = url
                    status.write_text(url)
                    if getattr(gateway, "panel_link", ""):
                        print("Control Panel (rieng tu):", gateway.panel_link, flush=True)
                    show_connection(gateway.mode, url, gateway.key)
                    if sys.stdin.isatty():
                        threading.Thread(target=read_controls, args=(controls, loop), daemon=True).start()
                else:
                    await asyncio.sleep(1)
                    continue
            try:
                action = await asyncio.wait_for(controls.get(), 0.5)
            except TimeoutError:
                continue
            if action == "s":
                break
            if action == "r":
                handle_shortcut(action, gateway, url)
            else:
                await asyncio.to_thread(handle_shortcut, action, gateway, url)
    finally:
        if proc.returncode is None:
            with contextlib.suppress(ProcessLookupError):
                proc.terminate()
            try:
                await asyncio.wait_for(proc.wait(), 4)
            except TimeoutError:
                proc.kill()
                await proc.wait()
        reader.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await reader
        status.unlink(missing_ok=True)
        stop.unlink(missing_ok=True)


def control(action):
    status = STATE / "status"
    if not status.exists() or time.time() - status.stat().st_mtime > 20:
        print("Chua co phien chia se.")
        return
    if action == "status":
        print(status.read_text())
        return
    (STATE / "stop").touch()
    for _ in range(100):
        if not status.exists():
            print("Da dung chia se.")
            return
        time.sleep(0.2)
    raise RuntimeError("Chua xac nhan dung. Kiem tra cua so Export URL.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", nargs="?", choices=("quick", "named", "status", "stop", "check", "clipboard-check"))
    parser.add_argument("--hostname")
    parser.add_argument("--start", action="store_true", default=os.name == "nt",
                        help="Tu khoi dong Basalt neu can (mac dinh tren Windows)")
    args = parser.parse_args()
    mode = args.action
    if mode == "clipboard-check":
        return clipboard_check()
    if not mode:
        choice = input("1. Quick (khong SSE)\n2. Named (SSE)\n3. Trang thai\n4. Dung\n5. Kiem tra Basalt\n0. Thoat\nChon: ").strip()
        mode = {"1": "quick", "2": "named", "3": "status", "4": "stop", "5": "check"}.get(choice)
        if not mode:
            return
    if mode in ("stop", "status"):
        return control(mode)
    if mode == "quick" and args.hostname:
        raise ValueError("--hostname chi dung cho Named Tunnel.")
    port, key = local_settings()
    if mode == "check":
        check_server(port, key)
        print(f"Basalt 127.0.0.1:{port} OK. API key hop le, da nhan danh sach model.")
        return
    if args.start and os.name != "nt" and not sys.platform.startswith("linux"):
        parser.error("--start chi ho tro Windows va Linux.")
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    with local_server(port, key, args.start):
        share(mode, args, port, key)


def share(mode, args, port, key):
    share_key = os.environ.get("BASALT_SHARE_KEY", "") or saved_key()
    if not share_key:
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            raise ValueError("Can BASALT_SHARE_KEY khi khong co terminal.")
        share_key = secrets.token_urlsafe(32)
    if share_key == key or not re.fullmatch(r"[a-zA-Z0-9_.~-]{32,128}", share_key):
        raise ValueError("Dung Internet API key rieng, 32-128 ky tu an toan cho URL.")
    host = token = ""
    if mode == "named":
        print("Chi dung tunnel rieng cua ban. Dat HTTP service tai " + GATEWAY)
        host = hostname(args.hostname or os.getenv("BASALT_SHARE_HOST") or input("Hostname: "))
        token = os.getenv("TUNNEL_TOKEN") or (getpass.getpass("Tunnel token: ") if sys.stdin.isatty() else "")
        if not token.strip():
            raise ValueError("Thieu tunnel token.")
    else:
        print("Quick Tunnel chi dung thu. Dat stream=false.")
    CACHE.mkdir(mode=0o700, exist_ok=True)
    dependencies()
    binary = connector()
    asyncio.run(serve(mode, host, token.strip(), port, key, share_key, binary))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Da dung chia se.")
    except (ValueError, EOFError, OSError, subprocess.SubprocessError, ImportError,
            http.client.HTTPException, RuntimeError) as exc:
        print(str(exc) if isinstance(exc, RuntimeError) or type(exc) is ValueError else
              f"Loi {type(exc).__name__}. Kiem tra Basalt, mang va cong 18088.", file=sys.stderr)
        sys.exit(1)
