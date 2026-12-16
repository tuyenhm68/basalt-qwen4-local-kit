"""Opt-in Localhost.run connector and loopback inference gateway. Python 3.12+."""
import argparse
import base64
import asyncio
import contextlib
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
import textwrap
import time

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path.home() / ".basalt-share"
STATE = CACHE / hashlib.sha256(os.fsencode(ROOT)).hexdigest()[:20]
GATEWAY_PORT = 8088
PANEL_PORT = 8089
GATEWAY = f"http://127.0.0.1:{GATEWAY_PORT}"
ROUTES = {"/v1/models": "GET", "/v1/chat/completions": "POST",
          "/v1/messages": "POST", "/v1/responses": "POST"}
MAX_BODY = 16 * 1024 * 1024
HEARTBEAT = 15
RECONNECT_DELAYS = (2, 5, 10, 20, 40)


def dependencies():
    # Keep the optional HTTP stack out of Basalt's environment.
    target = CACHE / f"http-3.14.5-{sys.implementation.cache_tag}-{sys.platform}"
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            env = dict(os.environ, PIP_CONFIG_FILE=os.devnull)
            for name in ("BASALT_SHARE_KEY", "BASALT_LOCAL_KEY"):
                env.pop(name, None)
            subprocess.run([sys.executable, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check",
                            "--no-input", "install", "--only-binary=:all:", "--target",
                            tmp, "aiohttp==3.14.5"], check=True, env=env)
            if not target.exists():
                Path(tmp).rename(target)
    sys.path.insert(0, str(target))


def curl():
    return str(Path(os.environ["SystemRoot"]) / "System32/curl.exe") if os.name == "nt" else "/usr/bin/curl"


def local_settings():
    settings = {}
    if os.name == "nt":
        for name in ("kit/Start-Qwen4.bat", "Start-Qwen4.bat", "run_qwen.bat"):
            path = ROOT / name
            if path.is_file():
                settings = dict(re.findall(r'(?im)^\s*set\s+"(MY_API_KEY|PORT)=([^"\r\n]*)"',
                                           path.read_text(encoding="utf-8-sig")))
                break
    key = os.getenv("BASALT_LOCAL_KEY") or settings.get("MY_API_KEY", "")
    port = int(os.getenv("BASALT_LOCAL_PORT") or settings.get("PORT", "8080"))
    if not key or key == "CHANGE-ME-BEFORE-LAN-USE" or not 0 < port < 65536:
        raise RuntimeError("Kiem tra API key va cong Basalt. Khong dung key mau.")
    if port in (GATEWAY_PORT, PANEL_PORT):
        raise RuntimeError(f"Cong {port} danh cho Export URL. Hay doi cong Basalt, vi du 8080.")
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
        launcher = next((ROOT / name for name in ("kit/Start-Qwen4.bat", "Start-Qwen4.bat", "run_qwen.bat")
                         if (ROOT / name).is_file()), None)
        if not launcher:
            raise RuntimeError("Khong tim thay Start-Qwen4.bat. Hay chay start.bat install.")
        command = [str(Path(os.environ["SystemRoot"]) / "System32/cmd.exe"),
                   "/d", "/c", ".\\" + str(launcher.relative_to(ROOT))]
        options = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    else:
        launcher = ROOT / "kit/start_qwen4.sh"
        if not launcher.is_file():
            launcher = ROOT / "start_qwen4.sh"
        if not launcher.is_file():
            launcher = ROOT / "ubuntu/start_qwen4.sh"
        if not launcher.is_file():
            raise RuntimeError("Khong tim thay start_qwen4.sh trong thu muc cai dat.")
        command = ["bash", str(launcher)]
        options = {"start_new_session": True}
    env = os.environ.copy()
    env.pop("BASALT_SHARE_KEY", None)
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
        start = "start.bat start" if os.name == "nt" else "bash start.sh start"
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
    def __init__(self, session, port, local_key, public_key):
        self.session = session
        self.port = port
        self.origin = f"http://127.0.0.1:{port}"
        self.local_key = local_key
        self.key = public_key
        self.stop_requested = False
        self.controls = asyncio.Queue()
        self.reading_controls = False
        self.last_announced_url = None
        self.public_url = ""
        self.reconnecting = False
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


def tunnel_command(binary, directory):
    env = {k: v for k, v in os.environ.items() if k.upper() in
           ("PATH", "SYSTEMROOT", "PROGRAMDATA", "WINDIR", "USERPROFILE", "HOME", "TEMP", "TMP", "LANG")}
    # ED25519 fingerprint checked against https://localhost.run/docs/security
    hosts = directory / "localhost-run.hosts"
    hosts.write_text("localhost.run ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAILVqOuSMnyeGDVO1lG6EaG5In/dXABCchhmHKkuRU2s9\n",
                     encoding="ascii")
    return [str(binary), "-F", "none", "-T", "-o", "BatchMode=yes", "-o", "IdentityAgent=none",
            "-o", "IdentitiesOnly=yes", "-o", "IdentityFile=none", "-o", "ConnectTimeout=15",
            "-o", "ServerAliveInterval=30", "-o", "ServerAliveCountMax=3", "-o", "ExitOnForwardFailure=yes",
            "-o", "StrictHostKeyChecking=yes", "-o", "GlobalKnownHostsFile=none",
            "-o", f'UserKnownHostsFile="{hosts.as_posix()}"', "-o", "HostKeyAlgorithms=ssh-ed25519",
            "-R", f"80:127.0.0.1:{GATEWAY_PORT}", "nokey@localhost.run"], env


async def read_connector(proc, urls):
    # Never echo connector output. Ignore banners and unrelated URLs.
    pattern = rb"https://[a-z0-9-]+\.(?:app\.)?lhr\.life(?=[\s/]|$)"
    reason = ""
    fatal = False
    async for line in proc.stdout:
        lower = line.lower()
        if b"host key verification failed" in lower or b"remote host identification has changed" in lower:
            fatal = True
            reason = "Khong xac minh duoc khoa may chu SSH. Kiem tra khoa Localhost.run."
        elif b"permission denied (" in lower or b"bad configuration option" in lower:
            fatal = True
            reason = "SSH tu choi xac thuc hoac cau hinh khong hop le."
        elif not reason:
            if b"could not resolve hostname" in lower:
                reason = "DNS khong phan giai duoc localhost.run"
            elif b"timed out" in lower or b"timeout, server" in lower:
                reason = "SSH het thoi gian cho"
            elif b"connection reset" in lower or b"broken pipe" in lower:
                reason = "Ket noi SSH bi ngat"
        match = re.search(pattern, line)
        if match:
            urls.put_nowait(match[0].decode())
    return reason, fatal


def ssh_binary():
    binary = shutil.which("ssh")
    if not binary:
        raise RuntimeError("Can OpenSSH Client (Ubuntu: sudo apt install openssh-client).")
    return binary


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
                print("Khong copy duoc Admin API key. Thu: bash start.sh clipboard-check", flush=True)
        elif action == "p":
            if getattr(gateway, "panel_link", ""):
                print("Control Panel (rieng tu):", gateway.panel_link, flush=True)
            else:
                print("Control Panel khong kha dung.", flush=True)
        elif action == "k":
            print("Internet API key:", gateway.key, flush=True)
        elif action == "l":
            print("Basalt UI (may nay):", gateway.origin, flush=True)
            addresses = lan_addresses()
            for addr in addresses:
                print(f"Basalt UI (LAN): http://{addr}:{gateway.port}", flush=True)
            if not addresses:
                print("Khong tim thay IPv4 LAN. Kiem tra ipconfig hoac ip addr.", flush=True)


def announce_connection(gateway, url):
    if gateway.last_announced_url is None:
        if getattr(gateway, "panel_link", ""):
            print("Control Panel (rieng tu):", gateway.panel_link, flush=True)
        print(f"\nDirect Basalt API (Truc tiep)  | Admin API key    | {gateway.origin}/v1")
        print(f"Basalt UI (Quan tri)           | Admin API key    | {gateway.origin}/")
        print(f"Local API URL (Qua gateway)    | Internet API key | {GATEWAY}/v1")
        show_connection(url)
    elif gateway.last_announced_url != url:
        print("New Internet URL (URL moi) | Internet API key |", url, flush=True)
    elif gateway.reconnecting:
        print("Reconnected (Da ket noi lai).", flush=True)
    gateway.last_announced_url = url


def show_connection(url):
    rows = (
        ("Enter", "Sao chep Internet API key", "Copy Internet API key"),
        ("A + Enter", "Sao chep Admin API key", "Copy admin API key"),
        ("C + Enter", "Sao chep URL Internet", "Copy Internet URL"),
        ("L + Enter", "Xem dia chi Basalt UI", "Show Basalt UI addresses"),
        ("P + Enter", "Xem link Control Panel", "Show private panel link"),
        ("K + Enter", "Hien Internet API key", "Show Internet API key"),
        ("R + Enter", "Doi Internet API key", "Rotate Internet API key"),
        ("S + Enter", "Dung chia se", "Stop sharing"),
    )
    columns = shutil.get_terminal_size().columns
    width = min(max(18, columns - 17), max(len(en) + len(vi) + 3 for _, vi, en in rows))
    border = "+------------+" + "-" * (width + 2) + "+"

    def row(key, label):
        return f"| {key:<10} | {label:<{width}} |"

    lines = [f"Internet URL (Qua Internet)    | Internet API key | {url}", "", border, row("Key (Phim)", "Action (Chuc nang)"), border]
    for key, vi, en in rows:
        label = f"{en} ({vi})"
        parts = [label] if len(label) <= width else [en, f"({vi})"]
        for part in parts:
            for line in textwrap.wrap(part, width):
                lines.append(row(key, line))
                key = ""
    lines.append(border)
    if ssh_session():
        lines.extend(["", "SSH (OSC 52)"])
        for note in ("Copy to your local clipboard (Sao chep ve may cua ban).",
                     "Avoid logging sessions with API keys (Tranh ghi log phien co chua API key)."):
            lines.extend(textwrap.wrap(note, max(20, columns)))
    print("\n".join(lines), flush=True)


PANEL = f"http://127.0.0.1:{PANEL_PORT}"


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
    page = (Path(__file__).with_name("control_panel.html")).read_text(encoding="utf-8")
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
        if action == "url":
            return reply(gateway.public_url)
        if action == "admin":
            return reply(gateway.local_key)
        if action == "key":
            return reply(gateway.key)
        if action == "stop":
            gateway.stop_requested = True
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
        return reply(dict(models=models, url=gateway.public_url, local_url=GATEWAY + "/v1",
                          reconnecting=gateway.reconnecting,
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
                await web.TCPSite(runner, "127.0.0.1", PANEL_PORT).start()
                gateway.panel_link = PANEL + "/#" + token
            except (OSError, UnicodeError):
                print(f"Control Panel khong kha dung. Kiem tra control_panel.html va cong {PANEL_PORT}.")
        yield
    finally:
        if runner:
            await runner.cleanup()


async def serve(port, key, share_key, binary):
    from aiohttp import ClientSession, ClientTimeout, DummyCookieJar, web
    logging.getLogger("aiohttp.server").disabled = True
    async with ClientSession(timeout=ClientTimeout(total=None, sock_connect=8, sock_read=1800),
                             cookie_jar=DummyCookieJar(), read_bufsize=MAX_BODY) as session:
        gateway = Gateway(session, port, key, share_key)
        app = web.Application(client_max_size=MAX_BODY + 1)
        app.router.add_route("*", "/{rest:.*}", gateway.handle)
        runner = web.AppRunner(app, access_log=None, auto_decompress=False, handler_cancellation=True,
                               shutdown_timeout=2, keepalive_timeout=10)
        await runner.setup()
        try:
            await web.TCPSite(runner, "127.0.0.1", GATEWAY_PORT).start()
            async with control_panel(gateway):
                await tunnel(gateway, binary)
        finally:
            await runner.cleanup()


async def wait_controls(gateway, stop, delay):
    try:
        action = await asyncio.wait_for(gateway.controls.get(), delay)
    except TimeoutError:
        return
    if action == "s":
        gateway.stop_requested = True
    elif action == "c" and not gateway.public_url:
        print("Chua co URL da xac minh.", flush=True)
    elif action == "r":
        handle_shortcut(action, gateway, gateway.public_url)
    elif not stop.exists():
        await asyncio.to_thread(handle_shortcut, action, gateway, gateway.public_url)


async def tunnel(gateway, binary):
    STATE.mkdir(mode=0o700, exist_ok=True)
    stop, status = STATE / "stop", STATE / "status"
    stop.unlink(missing_ok=True)
    attempts = 0
    loop = asyncio.get_running_loop()
    try:
        while not stop.exists() and not gateway.stop_requested:
            failure = await run_connector(gateway, binary, stop, status)
            if not failure or stop.exists() or gateway.stop_requested:
                break
            message, stable = failure
            if stable:
                attempts = 0
            if attempts >= len(RECONNECT_DELAYS):
                raise RuntimeError(f"{message}. Da het {attempts} lan thu lai.")
            gateway.reconnecting = True
            status.write_text("Dang ket noi lai")
            delay = RECONNECT_DELAYS[attempts]
            attempts += 1
            print(f"{message}. Thu lai sau {delay}s ({attempts}/{len(RECONNECT_DELAYS)}).", flush=True)
            deadline = loop.time() + delay
            while not stop.exists() and not gateway.stop_requested and loop.time() < deadline:
                status.touch()
                await wait_controls(gateway, stop, min(0.5, deadline - loop.time()))
    finally:
        status.unlink(missing_ok=True)
        stop.unlink(missing_ok=True)


async def run_connector(gateway, binary, stop, status):
    connected_at = None
    args, env = tunnel_command(binary, STATE)
    proc = await asyncio.create_subprocess_exec(*args, env=env, stdin=subprocess.DEVNULL,
                                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    loop = asyncio.get_running_loop()
    urls = asyncio.Queue()
    reader = asyncio.create_task(read_connector(proc, urls))
    controls = gateway.controls
    ready = None
    url = ""
    try:
        print("Dang kiem tra Localhost.run...", flush=True)
        deadline = loop.time() + 100
        status.write_text("Dang ket noi")
        touched = loop.time()
        while not stop.exists() and not gateway.stop_requested:
            if loop.time() - touched >= 5:
                status.touch()
                touched = loop.time()
            if proc.returncode is not None:
                reason, fatal = await reader
                if fatal:
                    raise RuntimeError(reason)
                stable = connected_at is not None and loop.time() - connected_at >= 60
                return f"Localhost.run da dung ({proc.returncode}). {reason or 'Mat ket noi SSH'}", stable
            while not urls.empty():
                candidate = urls.get_nowait() + "/v1"
                if candidate != url:
                    url = candidate
                    gateway.public_url = ""
                    ready = False
                    status.write_text("Dang ket noi")
                    deadline = loop.time() + 100
            if not ready:
                if loop.time() >= deadline:
                    return "Het thoi gian xac minh URL Localhost.run", False
                if url and await verify_route(url, gateway.probe) and urls.empty():
                    ready = True
                    if connected_at is None:
                        connected_at = loop.time()
                    gateway.public_url = url
                    status.write_text(url)
                    announce_connection(gateway, url)
                    gateway.reconnecting = False
                    if sys.stdin.isatty() and not gateway.reading_controls:
                        gateway.reading_controls = True
                        threading.Thread(target=read_controls, args=(controls, loop), daemon=True).start()
                else:
                    await wait_controls(gateway, stop, 1)
                    continue
            await wait_controls(gateway, stop, 0.5)
    finally:
        gateway.public_url = ""
        with contextlib.suppress(OSError):
            status.write_text("Dang ngat ket noi")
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
    parser.add_argument("action", nargs="?", default="localhost", choices=("localhost", "status", "stop", "check", "clipboard-check"))
    parser.add_argument("--start", action="store_true", default=os.name == "nt",
                        help="Tu khoi dong Basalt neu can (mac dinh tren Windows)")
    args = parser.parse_args()
    mode = args.action
    if mode == "clipboard-check":
        return clipboard_check()
    if mode in ("stop", "status"):
        return control(mode)
    port, key = local_settings()
    if mode == "check":
        check_server(port, key)
        print(f"Basalt 127.0.0.1:{port} OK. API key hop le, da nhan danh sach model.")
        return
    if args.start and os.name != "nt" and not sys.platform.startswith("linux"):
        parser.error("--start chi ho tro Windows va Linux.")
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    with local_server(port, key, args.start):
        share(port, key)


def share(port, key):
    share_key = os.environ.get("BASALT_SHARE_KEY", "") or saved_key()
    if not share_key:
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            raise ValueError("Can BASALT_SHARE_KEY khi khong co terminal.")
        share_key = secrets.token_urlsafe(32)
    if share_key == key or not re.fullmatch(r"[a-zA-Z0-9_.~-]{32,128}", share_key):
        raise ValueError("Dung Internet API key rieng, 32-128 ky tu an toan cho URL.")
    print(f"[server] ready / network = Direct Basalt API (Truc tiep) | Port {port} | Admin API key")
    print("Localhost.run: SSE. URL co the thay doi. Khong dung du lieu nhay cam.")
    CACHE.mkdir(mode=0o700, exist_ok=True)
    dependencies()
    binary = ssh_binary()
    asyncio.run(serve(port, key, share_key, binary))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Da dung chia se.")
    except (ValueError, EOFError, OSError, subprocess.SubprocessError, ImportError,
            http.client.HTTPException, RuntimeError) as exc:
        print(str(exc) if isinstance(exc, RuntimeError) or type(exc) is ValueError else
              f"Loi {type(exc).__name__}. Kiem tra Basalt, mang va cong {GATEWAY_PORT}.", file=sys.stderr)
        sys.exit(1)
