import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kit"))
import local_panel as lp


class FakeAPI(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200 if self.path == "/v1/models" and
                           self.headers.get("Authorization") == "Bearer demo-key" else 401)
        self.end_headers()
        self.wfile.write(b'{"data":[{"id":"demo-model"}]}')

    def log_message(self, *args):
        pass


def serve(server):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class PanelTest(unittest.TestCase):
    def setUp(self):
        self.api = serve(ThreadingHTTPServer(("127.0.0.1", 0), FakeAPI))
        with patch.object(lp, "lan_addresses", return_value=["192.168.1.3"]):
            self.panel = serve(lp.Panel(self.api.server_port, "demo-key", 0))
        for server in (self.api, self.panel):
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)

    def post(self, path, **extra):
        conn = http.client.HTTPConnection(self.panel.host, timeout=5)
        headers = {"Origin": "http://" + self.panel.host, "Authorization": "Bearer " + self.panel.token}
        conn.request("POST", path, headers={**headers, **extra})
        response = conn.getresponse()
        result = response.status, json.loads(response.read())
        conn.close()
        return result

    def test_default_route_before_virtual_adapters(self):
        with patch.object(lp.sys, "platform", "win32"), patch.object(lp.socket, "socket") as probe, \
                patch.object(lp.socket, "gethostbyname_ex", return_value=("", [], ["172.17.0.1", "127.0.0.1"])):
            probe.return_value.__enter__.return_value.getsockname.return_value = ("192.168.1.3", 1234)
            self.assertEqual(lp.lan_addresses(), ["192.168.1.3", "172.17.0.1"])

    def test_status_and_key(self):
        code, data = self.post("/status")
        self.assertEqual(code, 200)
        self.assertEqual(data["models"], ["demo-model"])
        self.assertNotIn("demo-key", str(data))
        self.assertEqual(data["urls"], [f"http://{ip}:{self.api.server_port}/v1"
                                        for ip in ("127.0.0.1", "192.168.1.3")])
        self.assertEqual(self.post("/key"), (200, "demo-key"))
        self.panel.key = "wrong"
        self.assertEqual(self.post("/status")[1]["state"], "unauthorized")

    def test_private_access(self):
        self.assertEqual(self.panel.server_address[0], "127.0.0.1")
        for header in ("Host", "Origin", "Authorization"):
            self.assertEqual(self.post("/key", **{header: "invalid"})[0], 403)
        self.assertEqual(self.post("/stop")[0], 404)
        with self.assertRaises(OSError):
            lp.Panel(self.api.server_port, "unused", self.panel.server_port)
