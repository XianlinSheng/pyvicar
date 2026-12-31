"""Private, immutable file snapshots with one atomic pointer per presentation."""
import contextlib
import fcntl
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import tempfile
import time

kinds = ("text", "log", "csv", "json", "html", "image", "video", "audio", "download")
media = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".gif": "image/gif", ".webp": "image/webp", ".avif": "image/avif",
    ".mp4": "video/mp4", ".webm": "video/webm", ".mp3": "audio/mpeg",
    ".ogg": "audio/ogg", ".wav": "audio/wav", ".m4a": "audio/mp4",
}
formats = {ext: mime.split("/")[0] for ext, mime in media.items()}
formats.update({".html": "html", ".htm": "html", ".csv": "csv", ".json": "json",
                ".log": "log", ".txt": "text", ".md": "text", ".py": "text"})
log_limit = 1024 * 1024
storage_limit = 4 * 1024 ** 3


def workspace(path, create=False):
    root = Path(path).absolute()
    if create:
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = root.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("Use a new session path or an owner-only directory (0700)")
    marker = root / ".present-v1"
    if not marker.exists():
        if not create or any(root.iterdir()):
            raise ValueError("Choose a new empty session directory")
        marker.touch(mode=0o600)
    (root / "objects").mkdir(mode=0o700, exist_ok=True)
    return root.resolve()


@contextlib.contextmanager
def lock(root, name, wait=True):
    with (root / name).open("a") as file:
        fcntl.flock(file, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        yield


def read(path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def replace(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w") as file:
        try:
            json.dump(data, file, allow_nan=False)
            file.flush()
            os.replace(file.name, path)
        finally:
            if os.path.exists(file.name):
                os.unlink(file.name)


def clean_string(value, label):
    if not isinstance(value, str) or not value.strip() or len(value) > 512:
        raise ValueError(f"Expected a short, nonempty {label}")
    return value


def check_source(path):
    for part in (path, *path.parents):
        if part.is_symlink():
            raise ValueError(f"Symlinks cannot be published: {part}")
    if not path.is_file():
        raise ValueError(f"Expected a regular file: {path}")


def copy_source(path, target, budget):
    check_source(path)
    with path.open("rb") as source:
        before = os.fstat(source.fileno())
        if before.st_size > budget[0]:
            raise ValueError("Session exceeds 4 GiB. Use smaller files or a new session.")
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as dest:
            shutil.copyfileobj(source, dest, length=256 * 1024)
        after = path.stat()
        if (not os.path.samestat(before, after) or before.st_mtime_ns != after.st_mtime_ns
                or before.st_size != after.st_size or target.stat().st_size != before.st_size):
            raise ValueError(f"Source changed while publishing: {path}")
        budget[0] -= before.st_size


def snapshot(spec, base, dest, budget, previous=None, append=False):
    if set(spec) - {"id", "type", "title", "file", "text", "assets", "scripts"}:
        raise ValueError("Unknown item property")
    ident = spec["id"]
    if not isinstance(ident, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", ident):
        raise ValueError("Use letters, digits, underscores or hyphens for item IDs")
    if ("file" in spec) == ("text" in spec):
        raise ValueError("Each item needs exactly one file or text value")
    source = spec.get("file", "-")
    if source == "-" and "file" in spec:
        raise ValueError("Use text for inline content in a transaction")
    name = Path(source).name if source != "-" else ident + ".txt"
    suffix = Path(name).suffix.lower()
    kind = spec.get("type") or formats.get(suffix, "download")
    if kind not in kinds or (kind in ("image", "audio", "video") and formats.get(suffix) != kind):
        raise ValueError(f"Unsupported preview type for {name}: {kind}")
    if kind == "html" and source == "-":
        name = ident + ".html"
    scripts = spec.get("scripts", False)
    if not isinstance(scripts, bool) or (kind != "html" and (scripts or spec.get("assets"))):
        raise ValueError("Only HTML accepts scripts or assets")
    key = secrets.token_hex(16)
    folder = dest / key
    folder.mkdir()
    path = folder / name
    if source != "-":
        copy_source(base / source, path, budget)
    else:
        data = spec["text"].encode("utf-8")
        if len(data) > budget[0]:
            raise ValueError("Session exceeds 4 GiB")
        path.write_bytes(data)
        budget[0] -= len(data)
    title = spec.get("title") or (name if source != "-" else ident)
    if append:
        prior = b""
        if previous:
            if previous["type"] not in ("text", "log"):
                raise ValueError("Can only append to text or logs")
            old = dest.parent / "objects" / previous["key"] / previous["name"]
            prior = tail(old)
            title = spec.get("title") or previous["title"]
        data = (prior + tail(path))[-log_limit:]
        path.write_bytes(data.decode("utf-8", "replace").encode("utf-8"))
    assets = spec.get("assets", [])
    if not isinstance(assets, list):
        raise ValueError("assets must be a list of files or directories")
    for asset in assets:
        start = base / asset
        if start.is_symlink() or not start.name or start.name in (".", ".."):
            raise ValueError("Use a named asset file or folder without symlinks")
        if start.resolve() in dest.parents:
            raise ValueError("Keep the session outside the asset directory")
        paths = start.rglob("*") if start.is_dir() else [start]
        for child in paths:
            rel = child.relative_to(start.parent)
            if child.is_symlink() or any(p.startswith(".") for p in rel.parts):
                raise ValueError(f"Hidden or linked asset: {rel}")
            if child.is_dir():
                continue
            copy_source(child, folder / rel, budget)
    return dict(id=ident, title=clean_string(title, "title"), type=kind, name=name,
                scripts=scripts, key=key, size=path.stat().st_size)


def tail(path):
    with path.open("rb") as file:
        file.seek(max(0, path.stat().st_size - log_limit))
        return file.read(log_limit)


def collect(root, current):
    # Keep a grace period for recently replaced media. Open files survive unlink on Linux.
    keep = {i["key"] for i in current["items"]}
    objects = root / "objects"
    for child in objects.iterdir():
        if child.name in keep or not re.fullmatch("[a-f0-9]{32}", child.name):
            continue
        if time.time() - child.stat().st_mtime > 180:
            shutil.rmtree(child)
    return sum(p.stat().st_size for p in objects.rglob("*") if p.is_file())


def publish(root, doc, base, command):
    if not isinstance(doc, dict) or set(doc) - {"title", "state", "items", "expected_revision", "request_id"}:
        raise ValueError("Invalid presentation properties")
    specs = doc["items"]
    if not isinstance(specs, list) or not 1 <= len(specs) <= 100:
        raise ValueError("Supply 1 to 100 items")
    manifest = root / "current.json"
    with lock(root, "write.lock"):
        old = read(manifest, dict(revision=0, items=[], title=root.name, state=""))
        request = doc.get("request_id")
        recent = old.get("recent", [])
        if request is not None:
            clean_string(request, "request ID")
            if request in recent:
                return old
        revision = old["revision"]
        if doc.get("expected_revision", revision) != revision:
            raise ValueError(f"Revision conflict. Current revision is {revision}")
        budget = [storage_limit - collect(root, old)]
        items = {i["id"]: i for i in old["items"]} if command in ("put", "append") else {}
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            seen = set()
            for spec in specs:
                ident = spec["id"]
                if ident in seen:
                    raise ValueError(f"Duplicate item ID: {ident}")
                seen.add(ident)
                items[ident] = snapshot(spec, base, Path(tmp), budget, items.get(ident),
                                        command == "append")
            if len(items) > 100:
                raise ValueError("Limit of 100 items per presentation")
            title = clean_string(doc.get("title", old["title"]), "title")
            state = doc.get("state", old["state"])
            if not isinstance(state, str) or len(state) > 100:
                raise ValueError("state must be a short string")
            result = dict(title=title, state=state, revision=revision + 1, updated=time.time(),
                          items=list(items.values()), recent=(recent + ([request] if request else []))[-128:])
            for child in Path(tmp).iterdir():
                child.rename(root / "objects" / child.name)
            retained = {item["key"] for item in result["items"]}
            for item in old["items"]:
                if item["key"] not in retained:
                    os.utime(root / "objects" / item["key"], None)
            replace(manifest, result)
        return result
