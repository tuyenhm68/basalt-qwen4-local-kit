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
import json, sys, subprocess
args = sys.argv
if '--help' in args:
    print('--reasoning-budget-tokens N --fit-max-tokens')
    sys.exit()
def flag(name):
    return args[args.index('--'+name)+1]
assert flag('host') == '127.0.0.1'
assert flag('max-context') == '524288'
assert flag('max-running') == '1'
assert flag('ple-io') == 'direct'
if 'dmtp' in args:
    print('unsupported drafter')
    sys.exit(1)
child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
with open('children.txt', 'a') as log:
    print(child.pid, file=log)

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
    def test_limits(self):
        with patch.object(b.subprocess, "check_output", return_value="--reasoning-budget-tokens N --fit-max-tokens") as probe:
            for ctx, budget in [(8192,1024), (16384,2048), (32768,4096), (49153,6144),
                                (65536,8192), (204800,8192), (524288,8192), (1048576,8192)]:
                self.assertEqual(b.generation_flags(ctx),
                                 ["--reasoning-budget-tokens", str(budget), "--fit-max-tokens"])
            probe.return_value = "--fit-max-tokens"
            self.assertEqual(b.generation_flags(8192), ["--fit-max-tokens"])
            probe.return_value = "--reasoning-budget-tokens N"
            self.assertEqual(b.generation_flags(8192), ["--reasoning-budget-tokens","1024"])
            probe.side_effect = OSError()
            self.assertEqual(b.generation_flags(8192), [])

    def test_choice_and_reuse(self):
        with tempfile.TemporaryDirectory() as d, patch.object(b, "ROOT", Path(d)), \
                patch.object(b, "PROFILE", Path(d)/"profile.json"), \
                patch.object(b, "gpu_info", return_value=["test gpu", "123"]), \
                patch.dict(os.environ, dict(MAX_CONTEXT="131072", PLE_IO="direct")):
            model = b.ROOT/"models/pack.basalt"
            exe = b.ROOT/"bin"/("basalt.exe" if b.WINDOWS else "basalt")
            model.parent.mkdir()
            exe.parent.mkdir()
            exe.touch()
            model.write_bytes(b"abc")
            launcher = b.ROOT/"launcher"
            launcher.write_text('set "PLE_IO=direct"\n--host 0.0.0.0 --kv k8v4')
            identity = b.identity(model, exe, "test gpu")
            folder = b.ROOT/"benchmarks"
            folder.mkdir()
            rows = [dict(kv="k8v4", drafter="auto", tg=100),
                    dict(kv="int8", drafter="mtp", tg=110),
                    dict(kv="int8", drafter="dmtp", tg=999, error="HTTP 503"),
                    dict(kv="invalid", drafter="auto", tg=999),
                    dict(kv="int8", drafter="auto", tg="invalid")]
            report = dict(gpu="test gpu",model=model.name,context=65536,results=rows)
            (folder/"benchmark-1.json").write_text(json.dumps(report))
            (folder/"benchmark-2.json").write_text(json.dumps(dict(report,gpu="other")))
            (folder/"benchmark-3.json").write_text("{broken")
            cmd = b.tuned_command(launcher, "test-only", 8888)
            for flag, value in [("--kv","int8"),("--drafter","mtp"),("--port","8888"),
                                ("--max-context","131072"),("--ple-io","direct")]:
                self.assertEqual(cmd[cmd.index(flag)+1], value)
            before = b.PROFILE.read_bytes()
            with patch.object(b, "previous_result", side_effect=AssertionError):
                self.assertEqual(b.select_profile(identity, launcher)["kv"], "int8")
            self.assertEqual(b.PROFILE.read_bytes(),before)
            with patch.object(b, "benchmark", return_value=None) as run:
                self.assertIsNone(b.select_profile(dict(identity, engine=identity["engine"]+10**12), launcher))
                run.assert_called_once()
                b.PROFILE.write_text("not json")
                self.assertEqual(b.select_profile(identity, launcher)["drafter"], "mtp")
                b.PROFILE.with_suffix(".disabled").touch()
                self.assertIsNone(b.select_profile(identity, launcher))
                run.assert_called_once()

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
            source = (repo/'kit/benchmark.py').read_text(encoding="utf8")
            (root/'kit/benchmark.py').write_text(source.replace("def gpu_info():",
                "def gpu_info():\n    return ['Test GPU', '4096']"), encoding="utf8")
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
            proc = subprocess.run(cmd, cwd=root, env=env, input="", capture_output=True, text=True, timeout=110)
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
            for label in ("[1/8]", "Testing JSON output", "Progress: 100.0%", "ETA:", "Saved."):
                self.assertIn(label, proc.stdout)
            profile = root/'.basalt-performance.json'
            self.assertEqual(json.loads(profile.read_text())["drafter"], "dflash2")
            # Observe the exact server arguments after starting through the normal launcher.
            panel = (repo/"kit/local_panel.py").read_text(encoding="utf8")
            panel = panel.replace("def run_server(cmd, port, key):",
                                  "def run_server(cmd, port, key):\n    print('PROBE', cmd); return 0")
            (root/"kit/local_panel.py").write_text(panel.replace("port=8089", "port=0"), encoding="utf8")
            shutil.copy(repo/"kit/local_panel.html", root/"kit")
            if b.WINDOWS:
                shutil.copy(repo/"windows/Upgrade-Launcher.ps1", root/"kit")
                launcher.write_text('if not defined MAX_CONTEXT set "MAX_CONTEXT=32768"\n'
                                    f'set "MY_API_KEY=fixture"\nset "PORT={port}"\nset "PLE_IO=direct"\n'
                                    '--host 0.0.0.0 --kv k8v4')
            else:
                launcher.write_text(f"MY_API_KEY=fixture\nPORT={port}\nPLE_IO=direct\nMAX_CONTEXT=32768\n")
                (root/"kit/start_qwen4.sh").write_text("--host 0.0.0.0 --kv k8v4")
            start = subprocess.run(cmd[:-1]+["128K"], cwd=root, env=env, capture_output=True,
                                   text=True, timeout=20, check=True)
            self.assertIn("'--drafter', 'dflash2'", start.stdout)
            self.assertIn("'--max-context', '131072'", start.stdout)
            self.assertIn("'--kv', 'k8v4'", start.stdout)
            self.assertIn("'--reasoning-budget-tokens', '8192'", start.stdout)
            self.assertIn("'--fit-max-tokens'", start.stdout)
            self.assertNotIn("Starting automatic benchmark",start.stdout)
            profile.unlink()
            reuse = subprocess.run(cmd[:-1], cwd=root, env=env, capture_output=True,
                                   text=True, timeout=20, check=True)
            self.assertIn("Using benchmark-", reuse.stdout)
            self.assertIn("'--drafter', 'dflash2'", reuse.stdout)
            profile.unlink()
            for file in (root/"benchmarks").glob("*.json"):
                file.unlink()
            first = subprocess.run(cmd[:-1], cwd=root, env=env, input="", capture_output=True,
                                   text=True, timeout=110)
            self.assertEqual(first.returncode,0,first.stdout+first.stderr)
            self.assertIn("Starting automatic benchmark",first.stdout)
            self.assertIn("'--drafter', 'dflash2'", first.stdout)
            self.assertTrue(profile.exists())
            import psutil
            for pid in (root/"children.txt").read_text().splitlines():
                if psutil.pid_exists(int(pid)):
                    self.assertEqual(psutil.Process(int(pid)).status(), psutil.STATUS_ZOMBIE)
            subprocess.run(cmd[:-1]+["reset"], cwd=root, env=env, check=True, timeout=20)
            self.assertFalse(profile.exists())
            plain = subprocess.run(cmd[:-1]+["8K"], cwd=root, env=env, capture_output=True,
                                   text=True, timeout=20, check=True)
            self.assertIn("'--reasoning-budget-tokens', '1024'", plain.stdout)
            self.assertIn("'--fit-max-tokens'", plain.stdout)
            self.assertTrue(next((root/'benchmarks').glob('*.json')).exists())
