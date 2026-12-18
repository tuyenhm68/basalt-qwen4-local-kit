"""Offline benchmark tests. The fixture serves synthetic API responses on loopback."""
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

repo = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repo / "kit"))
import benchmark as b

SERVER = """
from http.server import BaseHTTPRequestHandler, HTTPServer
import json, sys
args = sys.argv
def flag(name):
    return args[args.index('--'+name)+1]
assert flag('host') == '127.0.0.1'
assert flag('max-context') == '524288'
assert flag('max-running') == '1'
assert flag('ple-io') == 'direct'
if 'dmtp' in args:
    print('unsupported drafter')
    sys.exit(1)

class Handler(BaseHTTPRequestHandler):
    def send_json(self, data):
        assert self.headers['Authorization'] == 'Bearer ' + flag('api-key')
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def do_GET(self):
        self.send_json({'data':[{'id':'local'}]})

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        assert req['model'] == 'local' and not req['stream']
        rate = 1000 if req['max_tokens'] == 32 else 123 if 'dflash2' in args else 50
        self.send_json(dict(choices=[{'message':{'content':'test'}}],
            usage=dict(completion_tokens=100),
            timings=dict(prompt_per_second=200, predicted_per_second=rate, draft_n=10, draft_n_accepted=7)))
HTTPServer(('127.0.0.1', int(flag('port'))), Handler).serve_forever()
"""


class BenchmarkTests(unittest.TestCase):
    def test_missing_timings(self):
        sample = b.metrics(dict(choices=[{}], usage=dict(completion_tokens=12)), 2)
        self.assertEqual(sample['end_to_end'], 6)
        self.assertIsNone(sample['tg'])
        self.assertIsNone(sample['acc'])

    def test_saved_settings(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {}, clear=True):
            bat = Path(d)/'server.bat'
            bat.write_text('if not defined MAX_CONTEXT set "MAX_CONTEXT=65536"\nset "PLE_IO=direct"\nset "PORT=8091"')
            self.assertEqual(b.settings(bat), (65536,'direct',8091))

    def test_matrix(self):
        with tempfile.TemporaryDirectory(prefix="Bench test ") as d:
            root = Path(d)
            for name in ("models","bin","serve","kit"):
                (root/name).mkdir()
            (root/'serve/server.py').write_text(SERVER)
            (root/'models/test.basalt').write_text("fixture")
            (root/'bin'/('basalt.exe' if b.WINDOWS else 'basalt')).touch()
            with socket.socket() as sock:
                sock.bind((b.HOST,0))
                port = sock.getsockname()[1]
            env = dict(os.environ, MAX_CONTEXT='512K')
            shutil.copy(repo/'kit/benchmark.py', root/'kit')
            if b.WINDOWS:
                shutil.copy(repo/'start.bat',root)
                (root/'kit/Find-Conda.ps1').write_text("'" + sys.executable.replace("'","''") + "'")
                launcher = root/'kit/Start-Qwen4.bat'
                launcher.write_text(f'set "MAX_CONTEXT=32768"\nset "PLE_IO=direct"\nset "PORT={port}"')
                cmd = ["cmd","/d","/c","start.bat","benchmark"]
            else:
                shutil.copy(repo/'start.sh',root)
                (root/'bin/basalt').chmod(0o755)
                (root/'kit/start_qwen4.sh').touch()
                (root/'kit/ubuntu_config.py').touch()
                (root/'kit/python-env.sh').write_text('runtime_python() { PY_BIN="$TEST_PYTHON"; }\ncuda_library_path() { :; }\n')
                env['TEST_PYTHON'] = sys.executable
                launcher = root/'.basalt-config'
                launcher.write_text(f'MAX_CONTEXT=32768\nPLE_IO=direct\nPORT={port}\n')
            if not b.WINDOWS:
                cmd = ["bash","start.sh","benchmark"]
            original = launcher.read_bytes()
            proc = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, timeout=90)
            self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
            self.assertEqual(original,launcher.read_bytes())
            report = json.loads(next((root/'benchmarks').glob('*.json')).read_text())
            self.assertEqual(len(report['results']),8)
            for row in report['results']:
                if row['drafter']=='dmtp':
                    self.assertIn('unsupported',row['error'])
                else:
                    self.assertEqual(len(row['samples']),3)
                    self.assertEqual(row['acc'],70)
                    self.assertEqual(row['tg'],123 if row['drafter']=='dflash2' else 50)
            self.assertIn('Best measured median TG: k8v4 / dflash2',proc.stdout)
