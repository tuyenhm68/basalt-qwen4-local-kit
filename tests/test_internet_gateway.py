"""Local-only integration tests. No external account, GPU or public URL."""
import asyncio
import contextlib
import io
import os
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kit"))
import internet_gateway as g

if __name__ == "__main__":
    g.CACHE.mkdir(mode=0o700, exist_ok=True)
    g.dependencies()
from aiohttp import ClientSession, web
from aiohttp.test_utils import TestServer, unused_port


@unittest.skipUnless(os.name == "nt", "Windows batch launcher")
class WindowsLauncher(unittest.TestCase):
    def test_auto_start_and_reuse(self):
        with tempfile.TemporaryDirectory(prefix="Basalt test ") as folder:
            root = Path(folder)
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            (root / "kit").mkdir()
            (root / "kit/Start-Qwen4.bat").write_text(
                f'@echo off\nset "PORT={port}"\nset "MY_API_KEY=private"\n'
                '"%TEST_PYTHON%" -B mock_server.py\n')
            (root / "mock_server.py").write_text("""
import http.server, os
class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200 if self.headers.get("Authorization") == "Bearer private" else 401)
        self.end_headers()
        self.wfile.write(b'{"data":[1]}')
http.server.HTTPServer(("127.0.0.1", int(os.environ["PORT"])), Handler).serve_forever()
""")
            def verify(*args):
                with patch.object(g.subprocess, "Popen") as launch:
                    with g.local_server(port, "private", True):
                        launch.assert_not_called()
                g.check_server(port, "private")

            with patch.object(g, "ROOT", root), patch.dict(os.environ, TEST_PYTHON=sys.executable,
                    BASALT_LOCAL_PORT="", BASALT_LOCAL_KEY=""), patch.object(g, "share", side_effect=verify) as share:
                for options in ([], ["localhost"]):
                    with patch.object(sys, "argv", ["gateway", *options]):
                        g.main()
                    with self.assertRaises(g.ServerOffline):
                        g.check_server(port, "private")
                self.assertEqual(share.call_count, 2)


class Shortcuts(unittest.TestCase):
    def test_export_ports(self):
        self.assertEqual(g.GATEWAY, "http://127.0.0.1:8088")
        self.assertEqual(g.PANEL, "http://127.0.0.1:8089")
        with patch.dict(os.environ, BASALT_LOCAL_KEY="test", BASALT_LOCAL_PORT="8080"):
            self.assertEqual(g.local_settings()[0], 8080)
            for port in ("8088", "8089"):
                os.environ["BASALT_LOCAL_PORT"] = port
                with self.assertRaisesRegex(RuntimeError, port):
                    g.local_settings()

    def test_panel_link_only_in_terminal(self):
        gw = g.Gateway(None, 8080, "admin", "public")
        gw.panel_link = "http://127.0.0.1:8089/#example"
        for interactive in (False, True):
            output = io.StringIO()
            with contextlib.redirect_stdout(output), patch.object(sys.stdin, "isatty", return_value=True), \
                    patch.object(output, "isatty", return_value=interactive):
                g.handle_shortcut("p", gw, "url")
            self.assertEqual(gw.panel_link in output.getvalue(), interactive)

    def test_shortcut_table(self):
        for columns in (35, 42, 65, 66, 80):
            for ssh in (True, False):
                with self.subTest(columns=columns, ssh=ssh), patch.object(g, "ssh_session", return_value=ssh), \
                        patch.object(g.shutil, "get_terminal_size", return_value=os.terminal_size((columns, 24))), \
                        contextlib.redirect_stdout(io.StringIO()) as out:
                    g.show_connection("https://example.com/v1")
                    text = out.getvalue()
                    table = [line for line in text.splitlines() if line.startswith(("+", "|"))]
                    self.assertIn("Key (Phim)", table[1])
                    self.assertIn("Action (Chuc nang)", table[1])
                    self.assertTrue(all(line.count("|") == 3 for line in table if line.startswith("|")))
                    if columns >= 66:
                        self.assertEqual(len(table), 12)
                    self.assertTrue(all(len(line) == len(table[0]) <= columns for line in table))
                    keys = [line.split("|")[1].strip() for line in table[3:-1]]
                    self.assertEqual(list(filter(bool, keys)), ["Enter"] + [k + " + Enter" for k in "ACLPKRS"])
                    actions = " ".join(line.split("|")[2].strip() for line in table[3:-1])
                    self.assertIn("Copy admin API key (Sao chep Admin API key)", actions)
                    self.assertIn("Stop sharing (Dung chia se)", actions)
                    self.assertEqual("OSC 52" in text, ssh)
                    self.assertEqual("Copy to your local clipboard (Sao chep ve may cua ban)." in
                                     " ".join(text.split()), ssh)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(g, "STATE", Path(tmp.name)))

    @patch.object(sys, "platform", "linux")
    @patch.dict(os.environ, {"SSH_CONNECTION": "test", "TERM": "xterm", "DISPLAY": ":0"}, clear=True)
    def test_ssh_shortcuts(self):
        gw = g.Gateway(None, 8080, "admin", "public")
        url = "https://example.com/v1"
        output = io.StringIO()
        with contextlib.redirect_stdout(output), patch.object(output, "isatty", return_value=True), \
                patch.object(sys.stdin, "isatty", return_value=True), patch.object(g, "copy_clipboard") as local:
            g.show_connection(url)
            self.assertNotIn("public", output.getvalue())
            self.assertNotIn("\x1b]52;", output.getvalue())
            for action, expected in [("", "public"), ("a", "admin"), ("c", url)]:
                output.seek(0)
                output.truncate()
                g.handle_shortcut(action, gw, url)
                encoded = g.base64.b64encode(expected.encode()).decode()
                self.assertTrue(output.getvalue().startswith(f"\x1b]52;c;{encoded}\x07"))
            with patch.object(g, "send_osc52") as send:
                g.clipboard_check()
                send.assert_called_once_with("Basalt-clipboard-test")
            local.assert_not_called()

    @patch.object(sys, "platform", "linux")
    @patch.dict(os.environ, {"SSH_TTY": "test"}, clear=True)
    def test_ssh_no_redirect(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), patch.object(sys.stdin, "isatty", return_value=True):
            g.handle_shortcut("a", g.Gateway(None, 8080, "admin", "public"), "url")
        self.assertNotIn("\x1b]52;", output.getvalue())
        self.assertNotIn("admin", output.getvalue())

    @patch.object(g, "ssh_session", return_value=False)
    def test_clipboard_check_uses_sample_only(self, _ssh):
        with patch.object(g, "clipboard_commands", return_value=[["wl-copy"], ["xclip"]]), \
                patch.object(g.shutil, "which", return_value="/usr/bin/tool"), \
                patch.object(g.subprocess, "run") as run, contextlib.redirect_stdout(io.StringIO()):
            run.side_effect = [g.subprocess.TimeoutExpired("wl-copy", 5), g.subprocess.CompletedProcess([], 0)]
            g.clipboard_check()
            self.assertEqual(run.call_count, 2)
            for call in run.call_args_list:
                self.assertEqual(call.kwargs["input"], b"Basalt-clipboard-test")


    @patch.object(g, "ssh_session", return_value=False)
    def test_keys_and_addresses(self, _ssh):
        gw = g.Gateway(None, 8091, "admin-secret", "internet-secret")
        capture = io.StringIO()
        with contextlib.redirect_stdout(capture), patch.object(capture, "isatty", return_value=True), \
                patch.object(sys.stdin, "isatty", return_value=True), \
                patch.object(g, "lan_addresses", return_value=["192.168.1.9"]), \
                patch.object(g, "copy_clipboard", return_value=True) as copy:
            def press(action):
                g.handle_shortcut(action, gw, "https://example.com/v1")
            press("")
            copy.assert_called_with("internet-secret")
            press("c")
            copy.assert_called_with("https://example.com/v1")
            press("l")
            press("r")
            self.assertNotEqual(gw.key, "internet-secret")
            press("a")
            copy.assert_called_with("admin-secret")
            copy.return_value = False
            press("a")
            press("k")
        self.assertIn("http://192.168.1.9:8091", capture.getvalue())
        self.assertIn(gw.key, capture.getvalue())
        self.assertNotIn("admin-secret", capture.getvalue())


class Sharing(unittest.IsolatedAsyncioTestCase):
    async def test_local_check(self):
        with patch.object(sys, "argv", ["gateway", "check"]), patch.object(
            g, "local_settings", return_value=(self.server.port, "private")
        ), patch.object(g, "dependencies") as deps:
            await asyncio.to_thread(g.main)
            deps.assert_not_called()
        with self.assertRaisesRegex(RuntimeError, "API key"):
            await asyncio.to_thread(g.check_server, self.server.port, "wrong")
        with patch.object(g.http.client.HTTPConnection, "request", side_effect=ConnectionRefusedError):
            with self.assertRaisesRegex(RuntimeError, "127.0.0.1:8091/v1/models"):
                g.check_server(8091, "private")

    async def asyncSetUp(self):
        self.auth = {"Authorization": "Bearer " + "x"*40}
        self.received = []

        async def upstream(request):
            self.received.append((request.raw_path, dict(request.headers)))
            if request.headers.get("Authorization") != "Bearer private":
                return web.Response(status=401)
            if request.method == "GET":
                return web.json_response({"data": [{"id": "test"}]})
            obj = await request.json()
            if obj.get("stream"):
                await asyncio.sleep(0.08)
                if obj.get("fail"):
                    return web.Response(status=400)
                out = web.StreamResponse(headers={"Content-Type": "text/event-stream"})
                await out.prepare(request)
                await out.write(b"data: hello\n\n")
                await asyncio.sleep(0.08)
                await out.write(b"data: [DONE]\n\n")
                return out
            return web.json_response({"ok": True})

        local = web.Application()
        local.router.add_route("*", "/{rest:.*}", upstream)
        self.server = TestServer(local)
        await self.server.start_server()
        self.addAsyncCleanup(self.server.close)
        self.client = ClientSession()
        self.addAsyncCleanup(self.client.close)
        self.gw = g.Gateway(self.client, self.server.port, "private", "x"*40)
        public = web.Application(client_max_size=g.MAX_BODY+1)
        public.router.add_route("*", "/{rest:.*}", self.gw.handle)
        self.public = TestServer(public)
        await self.public.start_server()
        self.addAsyncCleanup(self.public.close)

    async def test_panel(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(g, "STATE", Path(tmp)), \
                patch.dict(os.environ, BASALT_SHARE_KEY=""):
            self.gw.public_url = "https://example.com/v1"
            panel = TestServer(g.panel_app(self.gw, "sample"))
            await panel.start_server()
            self.addAsyncCleanup(panel.close)
            headers = {"Host": "127.0.0.1:8089", "Origin": g.PANEL, "Authorization": "Bearer sample"}
            async def post(action, **changes):
                return await self.client.post(panel.make_url("/panel/" + action), headers=headers | changes)
            for changes in (dict(Authorization=""), dict(Host="example.com"), dict(Origin="https://example.com")):
                self.assertEqual((await post("admin", **changes)).status, 403)
            for route in ("/panel/admin", "/panel/key", "/panel/status", "/panel/stop"):
                response = await self.client.post(self.public.make_url(route), headers=self.auth)
                self.assertIn(response.status, (403, 404, 405))
            status = await (await post("status")).json()
            self.assertEqual(status["models"], ["test"])
            self.assertEqual(status["local_url"], "http://127.0.0.1:8088/v1")
            self.assertNotIn("private", str(status))
            self.assertNotIn(self.gw.key, str(status))
            self.assertEqual(await (await post("admin")).json(), "private")
            self.assertEqual(await (await post("url")).json(), self.gw.public_url)
            self.gw.public_url = ""
            self.assertEqual(await (await post("url")).json(), "")
            self.gw.reconnecting = True
            retry = await (await post("status")).json()
            self.assertEqual(retry["local_url"], status["local_url"])
            original = await (await post("key")).json()
            self.assertFalse(g.saved_key())
            self.assertEqual((await post("save")).status, 200)
            self.assertEqual(g.saved_key(), original)
            with patch.object(g, "dependencies"), patch.object(g, "ssh_binary"), \
                    patch.object(g, "serve", new=AsyncMock()) as serve:
                await asyncio.to_thread(g.share, self.server.port, "private")
                self.assertEqual(serve.call_args.args[2], original)
            await post("rotate")
            self.assertNotEqual(g.saved_key(), original)
            self.assertEqual(g.saved_key(), self.gw.key)
            with patch.dict(os.environ, BASALT_SHARE_KEY="managed"):
                self.assertEqual((await post("forget")).status, 409)
            await post("forget")
            self.assertFalse(g.saved_key())
            await post("stop")
            self.assertTrue((g.STATE / "stop").exists())

    async def test_auth_and_routes(self):
        await asyncio.to_thread(g.check_server, self.server.port, "private")
        self.received.clear()
        for route in ("/", "/api/logs", "/api/monitor", "/api/state", "/v1/models?test=1",
                      "/v1/models/", "/v1/chat/completions"):
            async with self.client.get(self.public.make_url(route), headers=self.auth) as r:
                self.assertEqual(r.status, 404)
        url = self.public.make_url("/v1/models")
        for headers in ({}, {"Authorization": "Bearer private"}, {"x-api-key": "wrong"}):
            async with self.client.get(url, headers=headers) as r:
                self.assertEqual(r.status, 401)
                self.assertEqual(r.headers["X-Basalt-Probe"], self.gw.probe)
        self.assertFalse(self.received)
        async with self.client.get(url, headers={**self.auth, "Cookie": "private=1"}) as r:
            self.assertEqual(r.status, 200)
        self.assertEqual(self.received[0][1]["Authorization"], "Bearer private")
        self.assertNotIn("Cookie", self.received[0][1])
        self.gw.key = "z"*40
        async with self.client.get(url, headers=self.auth) as r:
            self.assertEqual(r.status, 401)

    async def test_json_validation_and_limits(self):
        url = self.public.make_url("/v1/chat/completions")
        for data in ({"stream": "false"}, {"image_url": {"url": "file:///demo"}},
                     {"type": "image", "source": {"path": "/tmp/demo"}},
                     {"file_url": "https://example.invalid"}, {"type": "video", "source": "local.mp4"}):
            async with self.client.post(url, headers=self.auth, json=data) as r:
                self.assertEqual(r.status, 400)
        self.assertFalse(self.received)
        for path in ("/v1/chat/completions", "/v1/messages", "/v1/responses"):
            async with self.client.post(self.public.make_url(path), headers={"x-api-key": self.gw.key},
                                        json={"stream": False, "image_url": "data:image/png;base64,AAAA"}) as r:
                self.assertEqual(await r.json(), {"ok": True})
        self.gw.active = 2
        async with self.client.post(url, json={}, headers=self.auth) as r:
            self.assertEqual(r.status, 429)
        self.gw.active = 0
        self.gw.allowed = 0
        async with self.client.post(url, json={}, headers=self.auth) as r:
            self.assertEqual(r.status, 429)

    async def test_localhost_stream(self):
        url = self.public.make_url("/v1/chat/completions")
        with patch.object(g, "HEARTBEAT", .015):
            for fail in (False, True):
                async with self.client.post(url, headers=self.auth, json={"stream": True, "fail": fail}) as r:
                    self.assertEqual(r.content_type, "text/event-stream")
                    body = await r.text()
                    self.assertIn(": waiting", body)
                    if fail:
                        self.assertIn("event: error", body)
                    else:
                        self.assertIn("data: hello\n\n", body)
                        self.assertIn(": keep-alive", body)
                        self.assertIn("data: [DONE]", body)

    async def test_localhost_rotation(self):
        proc = AsyncMock()
        proc.stdout = asyncio.StreamReader()
        for domain in ("admin.localhost.run", "bad.app.lhr.life.invalid", "one.app.lhr.life", "two.lhr.life"):
            proc.stdout.feed_data(f"https://{domain}\r\n".encode())
        proc.stdout.feed_eof()
        urls = asyncio.Queue()
        await g.read_connector(proc, urls)
        self.assertEqual(urls.get_nowait(), "https://one.app.lhr.life")
        self.assertEqual(urls.get_nowait(), "https://two.lhr.life")
        self.assertTrue(urls.empty())
        with tempfile.TemporaryDirectory() as tmp:
            args, env = g.tunnel_command("ssh", Path(tmp))
            self.assertIn("80:127.0.0.1:8088", args)
            self.assertIn("StrictHostKeyChecking=yes", args)
            self.assertIn("IdentityFile=none", args)
            self.assertNotIn("BASALT_LOCAL_KEY", env)
            if g.shutil.which("ssh"):
                result = g.subprocess.run(["ssh", "-G", *args[1:]], env=env, capture_output=True, timeout=5)
                self.assertEqual(result.returncode, 0, result.stderr)

    async def test_verification(self):
        proc = AsyncMock()
        proc.returncode = 0
        proc.communicate.return_value = (b"HTTP/2 401\r\nX-Basalt-Probe: demo\r\n\r\n401", b"")
        with patch.object(g.asyncio, "create_subprocess_exec", return_value=proc) as spawn:
            self.assertTrue(await g.verify_route("https://test.invalid/v1", "demo"))
            with self.assertRaises(RuntimeError):
                await g.verify_route("https://test.invalid/v1", "wrong")
            self.assertNotIn("Authorization", str(spawn.call_args.args))
            proc.communicate.return_value = (b"HTTP/2 502\r\n\r\n502", b"")
            self.assertFalse(await g.verify_route("https://test.invalid/v1", "demo"))

    async def test_real_listener(self):
        port = unused_port()
        async def local_only(gateway, binary):
            panel = TestServer(g.panel_app(gateway, "sample"))
            await panel.start_server()
            self.addAsyncCleanup(panel.close)
            headers = {"Host": "127.0.0.1:8089", "Origin": g.PANEL, "Authorization": "Bearer sample"}
            async def post(action):
                async with self.client.post(panel.make_url("/panel/" + action), headers=headers) as r:
                    return await r.json()
            url = (await post("status"))["local_url"] + "/models"
            for action, expected in (("key", 200), ("admin", 401)):
                key = await post(action)
                async with self.client.get(url, headers={"Authorization": "Bearer " + key}) as response:
                    self.assertEqual(response.status, expected)
                    if expected == 200:
                        self.assertEqual((await response.json())["data"][0]["id"], "test")
        with patch.object(g, "tunnel", local_only), patch.object(g, "GATEWAY_PORT", port), \
                patch.object(g, "GATEWAY", f"http://127.0.0.1:{port}"), patch.object(sys.stdin, "isatty", return_value=False):
            await g.serve(self.server.port, "private", self.gw.key, None)

    async def test_announce_once(self):
        self.gw.panel_link = "private-panel-link"
        with contextlib.redirect_stdout(io.StringIO()) as out:
            g.announce_connection(self.gw, "first-url")
            g.announce_connection(self.gw, "second-url")
            self.gw.reconnecting = True
            g.announce_connection(self.gw, "third-url")
        lines = out.getvalue().splitlines()
        for address, key in ((self.gw.origin + "/v1", "Admin API key"), (g.GATEWAY + "/v1", "Internet API key"),
                             ("first-url", "Internet API key"), ("second-url", "Internet API key")):
            self.assertTrue(any(address in line and key in line for line in lines))
        self.assertNotIn(self.gw.key, out.getvalue())
        for item in ("private-panel-link", "Key (Phim)", "Local API URL", "first-url", "second-url", "third-url"):
            self.assertEqual(out.getvalue().count(item), 1, item)

    async def test_reconnect_after_255(self):
        from unittest.mock import Mock
        first, second = Mock(), Mock()
        for proc in (first, second):
            proc.stdout = asyncio.StreamReader()
            proc.returncode = None
            proc.wait = AsyncMock()
        first.stdout.feed_data(b"https://first.app.lhr.life\n")
        first.stdout.feed_eof()
        second.stdout.feed_data(b"https://second.app.lhr.life\n")
        second.stdout.feed_eof()
        key = self.gw.key
        with tempfile.TemporaryDirectory() as tmp, patch.object(g, "STATE", Path(tmp)), \
                patch.object(g, "RECONNECT_DELAYS", (0.01,)), patch.object(sys.stdin, "isatty", return_value=False):
            seen = []
            def ready(gateway, url):
                self.assertEqual(self.gw.public_url, url)
                self.assertEqual(self.gw.key, key)
                seen.append(url)
                if len(seen) == 1:
                    first.returncode = 255
                else:
                    (g.STATE / "stop").touch()

            async def verify(url, probe):
                self.assertFalse(self.gw.public_url)
                self.assertEqual(self.gw.reconnecting, bool(seen))
                return True

            with patch.object(g.asyncio, "create_subprocess_exec", side_effect=[first, second]), \
                    patch.object(g, "announce_connection", ready), patch.object(g, "verify_route", verify):
                await asyncio.wait_for(g.tunnel(self.gw, "ssh"), 6)
            self.assertEqual(seen, ["https://first.app.lhr.life/v1", "https://second.app.lhr.life/v1"])
            second.terminate.assert_called_once()
            self.assertFalse((g.STATE / "status").exists())

    async def test_retry_limits_and_stop(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(g, "STATE", Path(tmp)), \
                patch.object(g, "run_connector", return_value=("SSH 255", False)) as run:
            with patch.object(g, "RECONNECT_DELAYS", (0, 0)):
                with self.assertRaisesRegex(RuntimeError, "Da het 2"):
                    await g.tunnel(self.gw, "ssh")
                self.assertEqual(run.await_count, 3)
            run.reset_mock()
            self.gw.controls.put_nowait("s")
            await asyncio.wait_for(g.tunnel(self.gw, "ssh"), 1)
            self.assertEqual(run.await_count, 1)

    async def test_host_key_failure_is_fatal(self):
        proc = AsyncMock()
        proc.stdout = asyncio.StreamReader()
        proc.stdout.feed_data(b"Host key verification failed.\n")
        proc.stdout.feed_eof()
        proc.returncode = 255
        with tempfile.TemporaryDirectory() as tmp, patch.object(g, "STATE", Path(tmp)), \
                patch.object(g.asyncio, "create_subprocess_exec", return_value=proc) as spawn:
            with self.assertRaisesRegex(RuntimeError, "khoa may chu"):
                await g.tunnel(self.gw, "ssh")
            spawn.assert_awaited_once()

    async def test_connector(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)
            proc = AsyncMock()
            proc.stdout = asyncio.StreamReader()
            proc.stdout.feed_data(b"test.app.lhr.life tunneled, https://test.app.lhr.life\r\n")
            proc.stdout.feed_eof()
            proc.returncode = None
            from unittest.mock import Mock
            proc.terminate = Mock()
            async def probe(url, nonce):
                self.assertEqual(url, "https://test.app.lhr.life/v1")
                (state / "stop").touch()
                return nonce == self.gw.probe
            with patch.object(g, "STATE", state), patch.object(g, "verify_route", probe), \
                    patch.object(g.asyncio, "create_subprocess_exec", return_value=proc) as spawn, \
                    patch.object(sys.stdin, "isatty", return_value=False):
                await asyncio.wait_for(g.tunnel(self.gw, Path("ssh")), 5)
            self.assertIn("80:127.0.0.1:8088", spawn.call_args.args)
            proc.terminate.assert_called_once()
            self.assertFalse((state / "status").exists())


if __name__ == "__main__":
    unittest.main()
