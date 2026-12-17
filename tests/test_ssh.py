"""Exercise the actual Ubuntu launcher in an isolated SSH-like terminal."""
import base64
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from test_local_panel import FakeAPI, ThreadingHTTPServer, serve


@unittest.skipUnless(sys.platform.startswith("linux"), "requires Linux PTY")
class SSHTest(unittest.TestCase):
    def test_terminal(self):
        import pty
        import select
        import time

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        kit = root / "kit"
        kit.mkdir()
        repo = Path(__file__).resolve().parents[1]
        shutil.copy(repo / "start.sh", root)
        for name in ("local_panel.py", "local_panel.html", "ubuntu_config.py"):
            shutil.copy(repo / "kit" / name, kit)
        panel = kit / "local_panel.py"
        # Ignore the host's real default route and use the fixture hostname.
        panel.write_text(panel.read_text().replace("port=8089", "port=0").replace("192.0.2.1", "127.0.0.1"))
        api = serve(ThreadingHTTPServer(("127.0.0.1", 0), FakeAPI))
        self.addCleanup(api.server_close)
        self.addCleanup(api.shutdown)
        config = root / ".basalt-config"
        config.write_text(f"MY_API_KEY=demo-key\nPORT={api.server_port}\n")
        config.chmod(0o600)
        (kit / "python-env.sh").write_text('runtime_python() { PY_BIN="$TEST_PYTHON"; }\n')
        (kit / "start_qwen4.sh").write_text('echo launched >> "$TEST_ROOT/count"\nexec sleep 8\n')
        (root / "bin").mkdir()
        for name, output in (("hostname", "192.168.1.5"), ("basalt", "stub")):
            file = root / "bin" / name
            file.write_text("#!/bin/sh\necho " + output + "\n")
            file.chmod(0o755)
        env = dict(os.environ, SSH_CONNECTION="test", TERM="xterm", TEST_ROOT=str(root),
                   TEST_PYTHON=sys.executable, PATH=str(root / "bin") + ":" + os.environ["PATH"])
        for name in ("TMUX", "STY", "MY_API_KEY"):
            env.pop(name, None)
        args = ["bash", str(root / "start.sh")]
        blocked = subprocess.run(args + ["key"], env=env, input=b"", capture_output=True, timeout=5)
        self.assertNotEqual(blocked.returncode, 0)
        self.assertNotIn(b"\x1b]52;", blocked.stdout)
        self.assertNotIn(b"demo-key", blocked.stdout)

        def launch(*extra):
            master, slave = pty.openpty()
            proc = subprocess.Popen(args + list(extra), env=env, stdin=slave, stdout=slave, stderr=slave)
            os.close(slave)
            self.addCleanup(os.close, master)
            self.addCleanup(proc.wait, timeout=10)
            self.addCleanup(proc.terminate)
            return master, proc

        def expect(fd, needle):
            end = time.monotonic() + 5
            data = b""
            while needle not in data:
                if not select.select([fd], [], [], max(0, end - time.monotonic()))[0]:
                    self.fail(f"Terminal timeout: {data[-120:]!r}")
                data += os.read(fd, 8192)
            return data

        term, server = launch()
        expect(term, b"OSC 52")
        for cmd, letter, value in (("key", b"", "demo-key"), ("url", b"C", f"http://192.168.1.5:{api.server_port}/v1"),
                                   ("model", b"m", "demo-model")):
            packet = b"\x1b]52;c;" + base64.b64encode(value.encode()) + b"\x07"
            os.write(term, letter + b"\n")
            self.assertNotIn(b"demo-key", expect(term, packet))
            other, proc = launch(cmd)
            self.assertNotIn(b"demo-key", expect(other, packet))
            self.assertEqual(proc.wait(timeout=5), 0)
        os.write(term, b"K\n")
        expect(term, b"API key: demo-key")
        self.assertEqual((root / "count").read_text(), "launched\n")
        self.assertIsNone(server.poll())
        server.send_signal(2)
        self.assertEqual(server.wait(timeout=5), 130)
