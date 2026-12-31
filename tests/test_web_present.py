"""Exercise the standalone skill from a separate directory without site packages."""
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from urllib.parse import urlsplit


@unittest.skipUnless(sys.platform.startswith("linux"), "The presentation helper targets Linux")
class WebPresentTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.session = self.root / "review"
        self.script = Path(__file__).resolve().parents[1] / "skills/web-present/scripts/present.py"
        self.cmd = [sys.executable, "-B", "-S", str(self.script)]
        self.env = dict(os.environ, PYTHONPATH="")

    def cli(self, action, *args, data=None, fails=False):
        result = subprocess.run(
            [*self.cmd, action, self.session, *args, "--json"],
            input=data, text=True, capture_output=True, cwd=self.root, env=self.env, timeout=12,
        )
        if fails:
            self.assertNotEqual(result.returncode, 0)
            return result.stderr
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def snapshot(self):
        return json.loads((self.session / "current.json").read_text())

    def test_snapshot_transaction_and_rollback(self):
        path = self.root / "values.csv"
        path.write_text("time,u\n1,5\n")
        doc = {"items": [{"id": "plot", "file": "values.csv"}, {"id": "note", "text": "Ready"}]}
        status = self.cli("publish", "-", data=json.dumps(doc))
        self.assertFalse(status["running"])
        self.assertEqual(status["items"], ["plot", "note"])
        old = self.snapshot()
        path.write_text("new content")
        item = old["items"][0]
        copy = self.session / "objects" / item["key"] / item["name"]
        self.assertEqual(copy.read_text(), "time,u\n1,5\n")
        doc["items"].append({"id": "bad", "file": "missing"})
        self.cli("publish", "-", data=json.dumps(doc), fails=True)
        error = self.cli("put", "note", "-", "--expected-revision", "0", data="lost", fails=True)
        self.assertIn("Revision conflict", error)
        self.assertEqual(self.snapshot(), old)
        self.assertEqual(self.session.stat().st_mode & 0o077, 0)

    def test_append_and_deduplicate(self):
        self.cli("put", "summary", "-", data="First")
        for _ in range(2):
            self.cli("append", "events", "-", "--request-id", "event1", data="alpha\n")
        self.cli("append", "events", "-", "--follow", data="βeta\n")
        state = self.snapshot()
        self.assertEqual(state["revision"], 3)
        item = state["items"][1]
        log = self.session / "objects" / item["key"] / item["name"]
        self.assertEqual(log.read_text(), "alpha\nβeta\n")
        self.assertFalse(self.cli("status")["running"])

    def test_require_private_explicit_inputs(self):
        private = self.root / "private"
        private.write_text("Unrelated content")
        assets = self.root / "figures"
        assets.mkdir()
        (assets / "link").symlink_to(private)
        self.cli("put", "page", "-", "--as", "html", "--assets", "figures",
                 data="test", fails=True)
        self.cli("put", "single", "figures/link", fails=True)
        self.assertFalse((self.session / "current.json").exists())
        self.cli("put", "page", "-", "--as", "html", "--assets", "review",
                 data="test", fails=True)
        self.assertFalse((self.session / "current.json").exists())

    def launch(self, *args):
        try:
            with socket.socket() as probe:
                probe.bind(("127.0.0.1", 0))
        except PermissionError:
            self.skipTest("Requires permission to bind local test sockets")
        info = self.cli("open", "--wait", "10", "--lease", "3", "--grace", "1", *args)
        self.addCleanup(self.cli, "stop")
        self.address = urlsplit(info["url"])
        self.local_socket = info["socket"]
        self.server_port = info["port"] or self.address.port
        return info

    def http(self, path, *, auth=True, payload=None, headers=None):
        # Direct probes run on the server, outside the user's SSH tunnel.
        client = HTTPConnection("127.0.0.1", self.server_port, timeout=5)
        if self.local_socket:
            client.sock = socket.socket(socket.AF_UNIX)
            client.sock.settimeout(5)
            client.sock.connect(self.local_socket)
        request_headers = dict(headers or {})
        if auth:
            request_headers["Authorization"] = "Bearer " + self.address.fragment
        try:
            body = None if payload is None else json.dumps(payload)
            client.request("POST" if body else "GET", path, body=body, headers=request_headers)
            response = client.getresponse()
            return response.status, response.read(), response.headers
        finally:
            client.close()

    def wait_status(self, predicate):
        until = time.monotonic() + 6
        while time.monotonic() < until:
            status = self.cli("status")
            if predicate(status):
                return status
            time.sleep(0.08)
        self.fail(f"Unexpected status {status}")

    def test_browser_access_revision_and_close(self):
        self.cli("put", "a", "-", data="First")
        info = self.launch()
        self.assertNotIn("url", self.cli("status"))
        self.assertIn(b"viewer.js", self.http(self.address.path, auth=False)[1])
        first = {"tab": "1" * 32, "after": 0}
        second = {"tab": "2" * 32, "after": 0}
        self.assertEqual(self.http("/poll", payload=first, auth=False)[0], 403)
        self.assertEqual(self.http("/poll", payload=first, headers={"Origin": "null"})[0], 403)
        initial = json.loads(self.http("/poll", payload=first)[1])
        self.assertNotIn("key", initial["items"][0])
        self.assertEqual(initial["revision"], 1)
        self.http("/poll", payload=second)
        self.wait_status(lambda status: status["tabs"] == 2)
        self.http("/leave", payload=first)
        self.wait_status(lambda status: status["tabs"] == 1)
        self.cli("put", "a", "-", data="Second")
        second["after"] = 1
        update = json.loads(self.http("/poll", payload=second)[1])
        self.assertEqual(update["revision"], 2)
        self.assertEqual(self.cli("status", "--link")["url"], info["url"])
        path = update["items"][0]["url"]
        self.assertEqual(json.loads(self.http(path + "?preview")[1])["text"], "Second")
        self.http("/leave", payload=second)
        self.wait_status(lambda status: not status["running"])
        self.assertFalse(self.cli("put", "a", "-", data="After close")["running"])
        self.assertFalse((self.session / "runtime.json").exists())

    def test_unix_socket_and_ranges(self):
        (self.root / "sample.mp4").write_bytes(b"0123456789")
        self.cli("put", "sample", "sample.mp4")
        info = self.launch("--unix", "--ssh", "user@node", "--jump", "login")
        self.assertIsNone(info["port"])
        self.assertIn("-J login", info["tunnel"])
        self.assertIn("127.0.0.1:8765:" + info["socket"], info["tunnel"])
        data = json.loads(self.http("/poll", payload={"tab": "e" * 32, "after": 0})[1])
        path = data["items"][0]["url"]
        status, body, headers = self.http(path, auth=False, headers={"Range": "bytes=3-6"})
        self.assertEqual((status, body, headers["Content-Range"]), (206, b"3456", "bytes 3-6/10"))
        self.assertEqual(self.http(path, headers={"Range": "bytes=-2"})[1], b"89")
        self.assertEqual(self.http(path, headers={"Range": "bytes=20-"})[0], 416)
        self.cli("stop")
        self.assertFalse(Path(info["socket"]).exists())

    def test_silent_tab_expires(self):
        self.cli("put", "progress", "-", data="Ready")
        self.launch()
        self.http("/poll", payload={"tab": "a" * 32, "after": 0})
        self.wait_status(lambda status: not status["running"])

    def test_no_visit_and_reopen(self):
        self.cli("put", "report", "-", data="Ready")
        first = self.launch("--wait", "1", "--ssh", "demo")
        self.assertIn(f"127.0.0.1:8765:127.0.0.1:{first['port']} demo", first["tunnel"])
        # A readiness check is not a visit.
        self.assertEqual(self.http(self.address.path, auth=False)[0], 200)
        self.wait_status(lambda status: not status["running"])
        reopened = self.launch()
        self.assertEqual(reopened["revision"], first["revision"])
        self.assertNotEqual(reopened["url"], first["url"])
