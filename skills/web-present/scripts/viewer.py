"""Local browser transport. All publication happens outside HTTP."""
import csv
import io
import json
import os
from pathlib import Path
import re
import secrets
import signal
import socketserver
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import quote, unquote, urlsplit

from publication import lock, media, read, replace, tail

assets = Path(__file__).resolve().parents[1] / "assets"
static = {"viewer.html": "text/html", "viewer.js": "text/javascript", "viewer.css": "text/css"}


class Session:
    def __init__(self, root, args):
        self.root = root
        self.args = args
        self.secret = secrets.token_urlsafe(32)
        self.instance = secrets.token_hex(10)
        self.cv = threading.Condition()
        self.started = time.monotonic()
        self.empty_since = None
        self.seen = False
        self.tabs = {}
        self.objects = {}
        self.stamp = None
        self.stopped = False
        self.last_status = None
        self.refresh()

    def refresh(self):
        path = self.root / "current.json"
        info = path.stat()
        stamp = (info.st_ino, info.st_mtime_ns)
        if stamp == self.stamp:
            return
        doc = read(path)
        with self.cv:
            previous = {item["key"]: token for token, (item, _) in self.objects.items()}
            now = time.monotonic()
            for token, (item, expiry) in list(self.objects.items()):
                if expiry is None:
                    self.objects[token] = (item, now + 180)
            public = []
            for item in doc["items"]:
                token = previous.get(item["key"]) or secrets.token_urlsafe(32)
                self.objects[token] = (item, None)
                public.append(dict(id=item["id"], title=item["title"], type=item["type"],
                                   name=item["name"], size=item["size"], scripts=item["scripts"],
                                   url="/files/" + token + "/" + quote(item["name"])))
            self.doc = {k: doc[k] for k in ("revision", "title", "state", "updated")}
            self.doc["items"] = public
            self.stamp = stamp
            self.cv.notify_all()

    def contact(self, tab, after, leave):
        with self.cv:
            if leave:
                self.tabs.pop(tab, None)
                self.cv.notify_all()
                return {}
            now = time.monotonic()
            self.seen = True
            self.empty_since = None
            self.tabs[tab] = (now, after)
            self.cv.wait_for(lambda: self.stopped or tab not in self.tabs
                             or self.doc["revision"] != after,
                             timeout=min(15, self.args.lease / 3))
            if self.stopped:
                return {"stopped": True}
            return self.doc if self.doc["revision"] != after else {"revision": after}

    def tick(self):
        self.refresh()
        now = time.monotonic()
        with self.cv:
            for token, (_, expiry) in list(self.objects.items()):
                if expiry is not None and now >= expiry:
                    del self.objects[token]
            for tab, (last, _) in list(self.tabs.items()):
                if now - last >= self.args.lease:
                    del self.tabs[tab]
            deadline = None
            if self.tabs:
                self.empty_since = None
            elif self.empty_since is None and not self.seen:
                deadline = self.started + self.args.wait
            else:
                if self.empty_since is None:
                    self.empty_since = now
                deadline = self.empty_since + self.args.grace
            if (deadline is not None and now >= deadline) or (self.root / "stop").exists():
                self.stopped = True
                self.cv.notify_all()
            status = dict(revision=self.doc["revision"], tabs=len(self.tabs),
                          acknowledged=[rev for _, rev in self.tabs.values()],
                          deadline=round(time.time() + deadline - now) if deadline else None)
        if status != self.last_status:
            replace(self.root / "status.json", status)
            self.last_status = status


def byte_range(header, size):
    if not header:
        return 0, size
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", header)
    if not match or not any(match.groups()):
        raise ValueError("Invalid range")
    first, last = match.groups()
    start = int(first) if first else max(0, size - int(last))
    end = min(size, int(last) + 1) if first and last else size
    if start >= end:
        raise ValueError("Empty range")
    return start, end


def preview(path, kind):
    limit = 128 * 1024
    if kind == "log":
        data = tail(path)[-limit:]
    else:
        with path.open("rb") as stream:
            data = stream.read(limit)
    truncated = len(data) < path.stat().st_size
    text = data.decode("utf-8-sig", errors="replace")
    if kind == "csv":
        rows = []
        try:
            for row in csv.reader(io.StringIO(text)):
                if len(rows) == 200:
                    truncated = True
                    break
                truncated |= len(row) > 50
                rows.append(row[:50])
            return dict(rows=rows, truncated=truncated)
        except csv.Error:
            pass
    if kind == "json" and not truncated:
        try:
            text = json.dumps(json.loads(text), indent=2, ensure_ascii=False)
        except (ValueError, RecursionError):
            pass
    return dict(text=text, truncated=truncated)


class Handler(BaseHTTPRequestHandler):
    timeout = 12

    def log_message(self, *args):
        pass  # Request URLs can contain capabilities.

    def valid_host(self):
        host = self.headers.get("Host", "")
        return (re.fullmatch(r"127\.0\.0\.1(?::[0-9]{1,5})?", host)
                and self.headers.get("Origin", "http://" + host) == "http://" + host)

    def headers_for(self, mime, length, status=200, policy=None):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(length))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", policy or
                         "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")

    def reply(self, obj, status=200):
        data = json.dumps(obj).encode()
        self.headers_for("application/json", len(data), status)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_POST(self):
        session = self.server.session
        if (not self.valid_host() or not secrets.compare_digest(
                self.headers.get("Authorization", "").encode(), ("Bearer " + session.secret).encode())):
            return self.reply({}, 403)
        if self.path not in ("/poll", "/leave", "/stop"):
            return self.reply({}, 404)
        try:
            length = int(self.headers["Content-Length"])
            if not 0 < length <= 1024:
                raise ValueError
            body = json.loads(self.rfile.read(length))
            tab = body["tab"]
            after = int(body["after"])
            if not re.fullmatch("[a-f0-9]{32}", tab):
                raise ValueError
        except (ValueError, KeyError, TypeError, RecursionError):
            return self.reply({}, 400)
        if self.path == "/stop":
            self.reply({"stopped": True})
            (session.root / "stop").touch()
            return
        self.reply(session.contact(tab, after, self.path == "/leave"))

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        if not self.valid_host():
            return self.reply({}, 403)
        session = self.server.session
        url = urlsplit(self.path)
        name = url.path[1:]
        if name == "s/" + session.instance:
            name = "viewer.html"
        if name in static:
            data = (assets / name).read_bytes()
            self.headers_for(static[name] + "; charset=utf-8", len(data))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)
            return
        match = re.fullmatch(r"/files/([a-zA-Z0-9_-]+)/(.+)", url.path)
        if not match:
            return self.reply({}, 404)
        token, raw = match.groups()
        with session.cv:
            entry = session.objects.get(token)
        rel = unquote(raw)
        if not entry or "\x00" in rel or any(s in ("", ".", "..") for s in rel.split("/")):
            return self.reply({}, 404)
        item = entry[0]
        folder = session.root / "objects" / item["key"]
        path = folder / rel
        if not path.is_file() or path.resolve() != path:
            return self.reply({}, 404)
        kind = item["type"] if rel == item["name"] else "asset"
        if url.query == "preview" and kind in ("text", "log", "csv", "json"):
            return self.reply(preview(path, kind))
        mime = media.get(path.suffix.lower(), "application/octet-stream")
        if kind == "html":
            mime = "text/html; charset=utf-8"
        elif kind == "asset":
            mime = {".css": "text/css", ".js": "text/javascript",
                    ".woff2": "font/woff2"}.get(path.suffix.lower(), mime)
        attachment = url.query == "download" or kind in ("download", "text", "log", "csv", "json")
        if attachment:
            mime = "application/octet-stream"
        rules = ("sandbox; default-src 'none'; base-uri 'none'; form-action 'none'; "
                 "style-src 'unsafe-inline' 'self'; img-src 'self' data:; "
                 "media-src 'self'; font-src 'self' data:; frame-ancestors 'self'")
        if kind == "html" and item["scripts"]:
            rules = rules.replace("sandbox;", "sandbox allow-scripts; script-src 'self' 'unsafe-inline';")
        with path.open("rb") as stream:
            size = os.fstat(stream.fileno()).st_size
            header = self.headers.get("Range")
            try:
                start, end = byte_range(header, size)
            except ValueError:
                self.headers_for("text/plain", 0, 416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            self.headers_for(mime, end - start, 206 if header else 200, rules)
            self.send_header("Accept-Ranges", "bytes")
            if header:
                self.send_header("Content-Range", f"bytes {start}-{end - 1}/{size}")
            if attachment:
                self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(path.name))
            self.end_headers()
            if self.command != "HEAD":
                stream.seek(start)
                while stream.tell() < end:
                    block = stream.read(min(end - stream.tell(), 256 * 1024))
                    if not block:
                        break
                    self.wfile.write(block)


class LimitedThreads(socketserver.ThreadingMixIn):
    daemon_threads = True
    request_queue_size = 32
    slots = threading.BoundedSemaphore(40)

    def process_request(self, request, client_address):
        if self.slots.acquire(False):
            super().process_request(request, client_address)
        else:
            self.shutdown_request(request)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            super().handle_error(request, client_address)


class TcpServer(LimitedThreads, HTTPServer):
    pass


class LocalServer(LimitedThreads, socketserver.UnixStreamServer):
    pass


def serve(root, args, ready=None):
    with lock(root, "viewer.lock", wait=False), tempfile.TemporaryDirectory(prefix="present-") as tmp:
        session = Session(root, args)
        server = (LocalServer(str(Path(tmp) / "view.sock"), Handler) if args.unix
                  else TcpServer(("127.0.0.1", 0), Handler))
        with server:
            server.session = session
            server.timeout = 0.25
            runtime = dict(instance=session.instance, secret=session.secret, pid=os.getpid(),
                           port=None if args.unix else server.server_address[1],
                           socket=server.server_address if args.unix else None)
            (root / "stop").unlink(missing_ok=True)
            session.tick()
            replace(root / "runtime.json", runtime)
            try:
                signal.signal(signal.SIGTERM, lambda *_: setattr(session, "stopped", True))
                if ready:
                    ready(runtime)
                while not session.stopped:
                    server.handle_request()
                    session.tick()
            finally:
                (root / "runtime.json").unlink(missing_ok=True)
                (root / "status.json").unlink(missing_ok=True)
                (root / "stop").unlink(missing_ok=True)
