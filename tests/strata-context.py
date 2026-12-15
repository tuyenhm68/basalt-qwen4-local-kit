"""Exercise the real PowerShell function with a temporary config and loopback server."""
import json
import subprocess
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == '/redirect/models':
            self.send_response(302)
            self.send_header('Location', '/v1/models')
            self.end_headers()
            return
        if self.headers.get('Authorization') != 'Bearer test':
            self.send_error(401)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"data":[{"id":"a","context_length":204800},{"id":"b","meta":{"n_ctx":32768}}]}')

server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}'
def provider(name, path='/v1', key='test'):
    return dict(name=name, kind='custom', protocol='openai-chat', baseUrl=url+path, apiKey=key,
                models=[dict(id=m, contextMax=65536, vision=True) for m in ('a','b','missing')])

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/'test file.json'
    for shell in ['powershell.exe', 'pwsh.exe']:
        for size in [1, 5]:
            config = [provider('basalt'),provider('basalt-redirect','/redirect'),
                      provider('other'),provider('basalt-bad',key='invalid'),provider('basalt-offline')][:size]
            if size == 5:
                config[-1]['baseUrl'] = 'http://127.0.0.1:1/v1'
            path.write_text(json.dumps(config), encoding='utf8')
            cmd = (". ./windows/Start-Strata.ps1; $testPath = '" + str(path).replace("'","''") +
                   "'; Sync-BasaltContext $testPath $false")
            run = subprocess.run([shell,'-NoProfile','-Command',cmd],cwd=root,capture_output=True,timeout=15)
            if run.returncode:
                raise RuntimeError(run.stderr.decode(errors='replace'))
            assert b'Bearer test' not in run.stdout
            config[0]['models'][0]['contextMax'] = 204800
            config[0]['models'][1]['contextMax'] = 32768
            assert json.loads(path.read_bytes()) == config
            print(shell, size, 'providers OK')
server.shutdown()
