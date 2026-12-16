"""Offline regression test for windows/ask.bat and installed launcher discovery."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class API(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if (self.path != "/v1/chat/completions" or
                self.headers.get("Authorization") != "Bearer " + self.server.expected or
                body["messages"][0]["content"] != "hello"):
            return self.send_error(401)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        self.wfile.write(b'data: {"choices":[{"delta":{"content":"reply-ok"}}]}\n\ndata: [DONE]\n\n')

    def log_message(self, *args):
        pass


with tempfile.TemporaryDirectory(prefix="Basalt test ") as tmp, ThreadingHTTPServer(("127.0.0.1", 0), API) as server:
    root = Path(tmp)
    folder = root / "windows"
    folder.mkdir()
    (root / "kit").mkdir()
    shutil.copy(Path(__file__).resolve().parents[1] / "windows/ask.bat", folder)
    env = {k: v for k, v in os.environ.items() if not k.startswith("ASK_") and k != "MY_API_KEY"}
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def run(expected, **extra):
        server.expected = expected
        result = subprocess.run(['cmd.exe', '/d', '/c', 'ask.bat', 'hello'], cwd=folder,
                                capture_output=True, env={**env, **extra}, timeout=15)
        if expected:
            assert result.returncode == 0 and b"reply-ok" in result.stdout, result
            assert expected.encode() not in result.stdout + result.stderr
        else:
            assert result.returncode != 0 and b"ASK_KEY" in result.stderr, result

    for path, key in [('run_qwen.bat', 'legacy-key'), ('Start-Qwen4.bat', 'root-key'),
                      ('kit/Start-Qwen4.bat', 'kit-key')]:
        (root / path).write_text(f'set "PORT={server.server_port}"\nset "MY_API_KEY={key}"\n')
        run(key)
    run('override-key', ASK_KEY='override-key')
    run(None, ASK_URL='https://example.invalid/v1/chat/completions')
    server.shutdown()
    print('PASS ask.bat local key, custom port, legacy launchers, override and remote isolation')
