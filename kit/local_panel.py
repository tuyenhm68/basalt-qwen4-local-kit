"""Loopback-only control panel. Its lifetime follows the foreground launcher."""
import base64
import contextlib
import hmac
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys
import threading


def lan_addresses():
    addresses = set()
    if sys.platform.startswith("linux"):
        with contextlib.suppress(OSError, subprocess.SubprocessError):
            addresses.update(subprocess.check_output(["hostname", "-I"], timeout=2,
                             stderr=subprocess.DEVNULL, text=True).split())
    if not addresses:
        with contextlib.suppress(OSError):
            addresses.update(socket.gethostbyname_ex(socket.gethostname())[2])
    # UDP connect asks the OS for the default source address without sending data.
    preferred = None
    with contextlib.suppress(OSError):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("192.0.2.1", 9))
            preferred = probe.getsockname()[0]
            addresses.add(preferred)
    nets = [ipaddress.ip_network(c) for c in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]
    private = [a for a in addresses if any(ipaddress.ip_address(a) in net for net in nets)]
    return sorted(private, key=lambda a: (a != preferred, a))


def models(port, key):
    # Never forward credentials to a proxy or follow a redirect.
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        conn.request("GET", "/v1/models", headers={"Authorization": "Bearer " + key})
        response = conn.getresponse()
        if response.status in (401, 403):
            return "unauthorized", []
        if response.status == 200:
            data = json.loads(response.read(1024 * 1024))
            ids = [m["id"] for m in data["data"] if isinstance(m, dict) and isinstance(m.get("id"), str)]
            if ids:
                return "ready", ids
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError):
        pass
    finally:
        conn.close()
    return "waiting", []


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, data=None):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8" if isinstance(data, bytes) else "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; "
                         "style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def dashboard(self):
        panel = self.server
        origin = "http://" + panel.host
        if self.headers.get("Host") != panel.host or self.headers.get("Origin", origin) != origin:
            return self.reply(403)
        target = self.path[len("/ui"):]
        path = target.partition("?")[0]
        public = path in ("/", "/api-monitor", "/health") or re.fullmatch(
            r"/(?:web|fonts)/[A-Za-z0-9_-]+\.(?:js|css|svg|png|woff2|ico)", path)
        headers = {}
        body = None
        if self.command == "POST":
            if self.headers.get("Origin") != origin or path not in (
                    "/api/pricing", "/api/totals-reset", "/api/monitor/clear", "/v1/load", "/v1/unload"):
                return self.reply(403)
        elif not public and path not in ("/api/state/stream", "/api/logs/stream", "/api/monitor"):
            return self.reply(404)
        if not public:
            if not hmac.compare_digest(self.headers.get("Authorization", "").encode(),
                                       ("Bearer " + panel.ui_token).encode()):
                return self.reply(401)
            headers["Authorization"] = "Bearer " + panel.key
        if self.command == "POST":
            size = self.headers.get("Content-Length", "")
            if not re.fullmatch("[0-9]{1,7}", size) or int(size) > 1024 * 1024:
                return self.reply(413)
            if self.headers.get_content_type() != "application/json" or self.headers.get("Transfer-Encoding"):
                return self.reply(400)
            body = self.rfile.read(int(size))
            headers["Content-Type"] = "application/json"

        # Only the fixed local Basalt instance receives the actual key. Never follow redirects.
        conn = http.client.HTTPConnection("127.0.0.1", panel.api_port, timeout=60)
        sent = False
        try:
            conn.request(self.command, target, body, headers)
            response = conn.getresponse()
            if 300 <= response.status < 400:
                return self.reply(502)
            self.send_response(response.status)
            self.send_header("Content-Type", response.getheader("Content-Type", "application/octet-stream"))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                             "img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.send_header("Connection", "close")
            self.end_headers()
            sent = True
            # read1 delivers live state/log events without waiting for a full buffer.
            while chunk := response.read1(65536):
                self.wfile.write(chunk)
        except (OSError, http.client.HTTPException, ValueError):
            if not sent:
                self.reply(502)
        finally:
            conn.close()

    def do_GET(self):
        if self.path.startswith("/ui/"):
            return self.dashboard()
        if self.path != "/" or self.headers.get("Host") != self.server.host:
            return self.reply(403)
        self.reply(200, self.server.page)

    def do_POST(self):
        if self.path.startswith("/ui/"):
            return self.dashboard()
        panel = self.server
        if (self.headers.get("Host") != panel.host or self.headers.get("Origin") != "http://" + panel.host
                or not hmac.compare_digest(self.headers.get("Authorization", "").encode(),
                                           ("Bearer " + panel.token).encode())):
            return self.reply(403)
        if self.path == "/login":
            return self.reply(200, panel.ui_token)
        if self.path == "/key":
            return self.reply(200, panel.key)
        if self.path != "/status":
            return self.reply(404)
        state, ids = models(panel.api_port, panel.key)
        self.reply(200, dict(state=state, models=ids, urls=panel.urls))


class Panel(ThreadingHTTPServer):
    allow_reuse_address = False

    def __init__(self, api_port, key, port=8089):
        self.page = Path(__file__).with_name("local_panel.html").read_bytes()
        self.api_port, self.key = api_port, key
        self.urls = [f"http://{ip}:{api_port}/v1" for ip in ["127.0.0.1", *lan_addresses()]]
        self.token = secrets.token_urlsafe(32)
        self.ui_token = "kit-" + secrets.token_urlsafe(32)
        super().__init__(("127.0.0.1", port), Handler)
        self.host = f"127.0.0.1:{self.server_port}"


SSH_HELP = """SSH / OSC 52 - Tranh ghi log phien SSH.
+-----------+-----------------------------------+---------------------+
| Enter     | Copy API key (Sao chep API key)   | bash start.sh key   |
| C + Enter | Copy LAN URL (Sao chep URL LAN)   | bash start.sh url   |
| M + Enter | Copy Model ID (Sao chep Model ID) | bash start.sh model |
| K + Enter | Show key (Hien key tren man hinh) | -                   |
+-----------+-----------------------------------+---------------------+"""


def ssh_terminal():
    return (sys.platform.startswith("linux")
            and any(os.getenv(name) for name in ("SSH_CONNECTION", "SSH_CLIENT", "SSH_TTY"))
            and sys.stdin.isatty() and sys.stdout.isatty()
            and os.getenv("TERM") != "dumb" and not os.getenv("TMUX") and not os.getenv("STY"))


def shortcut(action, port, key):
    if not ssh_terminal():
        print("Can SSH tuong tac (ssh -t), ngoai tmux/screen. Khong chuyen huong dau ra.", flush=True)
        return 1
    if action == "show":
        print("API key:", key, flush=True)
        return 0
    if action == "key":
        value = key
    elif action == "url":
        addresses = lan_addresses()
        if not addresses:
            print("Khong tim thay IP LAN.", flush=True)
            return 1
        value = f"http://{addresses[0]}:{port}/v1"
    elif action == "model":
        state, ids = models(port, key)
        if not ids:
            print("API key bi tu choi." if state == "unauthorized" else
                  "Chua co Model ID. Doi Basalt san sang roi thu lai.", flush=True)
            return 1
        if len(ids) > 1:
            print("Co nhieu model. Sao chep ID dau tien.", flush=True)
        value = ids[0]
    else:
        print(SSH_HELP, flush=True)
        return 2
    payload = base64.b64encode(value.encode("utf-8")).decode("ascii")
    print(f"\033]52;c;{payload}\007Da gui OSC 52 ({action}). Kiem tra khi dan.", flush=True)
    return 0


def run_server(cmd, port, key):
    if not ssh_terminal():
        return subprocess.call(cmd)
    import select
    actions = {"": "key", "c": "url", "m": "model", "k": "show"}
    with subprocess.Popen(cmd, stdin=subprocess.DEVNULL) as child:
        try:
            print(SSH_HELP, flush=True)
            while child.poll() is None:
                if not select.select([sys.stdin], [], [], 0.4)[0]:
                    continue
                line = sys.stdin.readline()
                if not line:
                    return child.wait()
                shortcut(actions.get(line.rstrip("\r\n").lower()), port, key)
            return child.returncode
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()


def main(launcher):
    if os.name == "nt":
        text = Path(launcher).read_text(encoding="utf-8-sig", errors="replace")
        settings = dict(re.findall(r'(?im)^\s*set\s+"(MY_API_KEY|PORT)=([^"\r\n]*)"', text))
        cmd = [str(Path(os.environ["SystemRoot"]) / "System32/cmd.exe"), "/d", "/c", launcher]
    else:
        settings = os.environ
        cmd = ["bash", launcher]
    key = settings.get("MY_API_KEY", "")
    port = int(settings.get("PORT") or 8080)
    if os.name != "nt" and launcher in ("key", "url", "model"):
        if key.strip() in ("", "CHANGE-ME-BEFORE-LAN-USE", "{MY_API_KEY}", "$MY_API_KEY", "${MY_API_KEY}"):
            print("Thieu API key. Hay chay bash start.sh truoc.")
            return 1
        return shortcut(launcher, port, key)
    root = Path(__file__).resolve().parents[1]
    if (root / ".basalt-performance.json").is_file() and key not in ("", "CHANGE-ME-BEFORE-LAN-USE"):
        import runpy
        benchmark = runpy.run_path(str(root / "kit/benchmark.py"))
        tuned = benchmark["tuned_command"](launcher, key, port)
        if tuned:
            os.chdir(root)
            cmd = tuned
    if not key or key == "CHANGE-ME-BEFORE-LAN-USE" or port == 8089:
        print("Bo qua Control Panel. Kiem tra API key va cong Basalt.", flush=True)
        return run_server(cmd, port, key)
    try:
        panel = Panel(port, key)
    except OSError:
        print("Control Panel khong kha dung. Kiem tra cong 8089 va kit/local_panel.html.", flush=True)
        return run_server(cmd, port, key)
    with panel:
        threading.Thread(target=panel.serve_forever, daemon=True).start()
        if len(panel.urls) > 1:
            print(f"LAN API: {panel.urls[1]}  |  Basalt UI: {panel.urls[1].rpartition('v1')[0]}", flush=True)
        print(f"Control Panel (rieng tu): http://{panel.host}/#{panel.token}", flush=True)
        try:
            return run_server(cmd, port, key)
        finally:
            panel.shutdown()


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1]))
    except KeyboardInterrupt:
        sys.exit(130)
