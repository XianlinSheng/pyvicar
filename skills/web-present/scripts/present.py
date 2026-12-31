#!/usr/bin/env python3
"""Publish a private, live browser presentation from a Linux shell."""
import argparse
import codecs
import json
import math
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time

from publication import kinds, lock, publish, read, workspace
from viewer import serve


def seconds(value):
    value = float(value)
    if not math.isfinite(value) or value < 1:
        raise argparse.ArgumentTypeError("Use a finite number of seconds, at least 1")
    return value


def destination(value):
    if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.@-]*", value):
        raise argparse.ArgumentTypeError("Use an SSH alias or user@host")
    return value


def parse():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("show", "publish a new layout and open or reuse its viewer"),
        ("put", "replace or add a named item"),
        ("append", "append text to a named log"),
        ("publish", "replace the layout from a JSON transaction"),
        ("open", "serve the current revision"),
        ("status", "inspect the viewer and revision"),
        ("stop", "stop only this viewer"),
    ):
        p = commands.add_parser(name, help=help_text)
        p.add_argument("session", type=Path, help="dedicated private session directory")
        p.add_argument("--json", action="store_true", help="print machine-readable status")
        if name in ("put", "append"):
            p.add_argument("id")
        if name == "append":
            p.add_argument("--follow", action="store_true", help="publish UTF-8 stdin in batches")
        if name in ("show", "put", "append", "publish"):
            p.add_argument("files", metavar="FILE", nargs="+" if name == "show" else 1,
                           help="file or - for standard input")
            p.add_argument("--expected-revision", type=int)
            p.add_argument("--request-id", help="deduplicate a transaction or append")
            p.add_argument("--state", help="optional task status to display")
        if name in ("show", "put", "append"):
            p.add_argument("--title")
        if name in ("show", "put"):
            p.add_argument("--as", dest="kind", choices=kinds)
            p.add_argument("--assets", action="append", default=[], metavar="PATH")
            p.add_argument("--scripts", action="store_true", help="allow JS in reviewed HTML")
        if name in ("show", "open", "status"):
            p.add_argument("--ssh", type=destination, help="SSH target for the user's tunnel")
            p.add_argument("--jump", type=destination)
            p.add_argument("--local-port", type=int)
        if name == "status":
            p.add_argument("--link", action="store_true", help="include the private URL")
        if name in ("show", "open"):
            p.add_argument("--foreground", action="store_true")
            p.add_argument("--unix", action="store_true", help="use an owner-only Unix socket")
            p.add_argument("--wait", type=seconds, default=600, help="seconds for first visit")
            p.add_argument("--lease", type=seconds, default=120, help="silent tab timeout")
            p.add_argument("--grace", type=seconds, default=20, help="seconds after last close")
    args = parser.parse_args()
    if getattr(args, "jump", None) and not args.ssh:
        parser.error("--jump needs --ssh")
    if getattr(args, "local_port", None) is not None and not 1 <= args.local_port <= 65535:
        parser.error("Invalid local port")
    if getattr(args, "local_port", None) and not args.ssh and not getattr(args, "unix", False):
        parser.error("--local-port requires --ssh or --unix")
    if getattr(args, "scripts", False) and "-" in args.files:
        parser.error("Use a reviewed HTML file with --scripts")
    if getattr(args, "follow", False) and (
        args.files != ["-"] or args.request_id or args.expected_revision is not None
    ):
        parser.error("--follow requires stdin without a request ID or revision guard")
    return args


def apply(root, args, chunk=None):
    base = Path.cwd()
    command = args.command
    if command == "publish":
        name = args.files[0]
        if name == "-":
            doc = json.load(sys.stdin)
        else:
            base = Path(name).absolute().parent
            doc = read(Path(name))
        if not isinstance(doc, dict):
            raise ValueError("Expected a JSON object")
    else:
        items = []
        doc = {"items": items}
        if command == "show" and args.title:
            doc["title"] = args.title
        if len(args.files) > 1 and (args.assets or args.scripts or args.files.count("-") > 1):
            raise ValueError("Use one HTML file with assets, and at most one stdin stream")
        for index, name in enumerate(args.files):
            ident = getattr(args, "id", None) or ("main" if index == 0 else f"item{index + 1}")
            spec = {"id": ident}
            if command == "append":
                spec["type"] = "log"
            else:
                spec.update(type=args.kind, assets=args.assets, scripts=args.scripts)
            if command != "show" and args.title:
                spec["title"] = args.title
            if name == "-":
                spec["text"] = sys.stdin.read() if chunk is None else chunk
            else:
                spec["file"] = name
            items.append(spec)
    if args.state is not None:
        doc["state"] = args.state
    if args.expected_revision is not None:
        doc["expected_revision"] = args.expected_revision
    if args.request_id is not None:
        doc["request_id"] = args.request_id
    return publish(root, doc, base, command)


def follow(root, args):
    decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
    while True:
        data = sys.stdin.buffer.read1(256 * 1024)
        text = decoder.decode(data, final=not data)
        if text:
            apply(root, args, text)
        if not data:
            break
        time.sleep(0.25)


def runtime(root):
    try:
        with lock(root, "viewer.lock", wait=False):
            return None
    except BlockingIOError:
        return read(root / "runtime.json")


def report(root, args, running, reveal=False):
    doc = read(root / "current.json", {})
    info = dict(session=str(root), running=bool(running), revision=doc.get("revision", 0),
                items=[item["id"] for item in doc.get("items", [])])
    if running:
        observed = read(root / "status.json", {})
        info.update(served_revision=observed.pop("revision", None), **observed)
        port = running["port"]
        info.update(port=port, socket=running["socket"])
        if reveal:
            local = args.local_port or (8765 if args.ssh or not port else port)
            if port and not args.ssh and local != port:
                raise ValueError("Use --ssh to specify a different forwarded port")
            if args.ssh or not port:
                remote = running["socket"] or f"127.0.0.1:{port}"
                cmd = ["ssh", "-NT", "-o", "ExitOnForwardFailure=yes"]
                if args.jump:
                    cmd.extend(["-J", args.jump])
                cmd.extend(["-L", f"127.0.0.1:{local}:{remote}", args.ssh or "USER@HOST"])
                info["tunnel"] = shlex.join(cmd)
            info["url"] = f"http://127.0.0.1:{local}/s/{running['instance']}#{running['secret']}"
    if args.json:
        print(json.dumps(info), flush=True)
    else:
        print(f"{root} · revision {info['revision']} · {len(info['items'])} items · "
              + (f"{info.get('tabs', 0)} tabs" if running else "viewer stopped"))
        if "tunnel" in info:
            print("Run on the browser machine", info["tunnel"], sep="\n")
        if "url" in info:
            print(info["url"])
        print(flush=True)


def launch(root, args):
    with lock(root, "launch.lock"):
        active = runtime(root)
        if active:
            if args.unix and not active["socket"]:
                raise ValueError("Stop the existing TCP viewer before switching to --unix")
            report(root, args, active, True)
            return
        if not read(root / "current.json"):
            raise ValueError("Publish some content first")
        (root / "runtime.json").unlink(missing_ok=True)
        cmd = [sys.executable, str(Path(__file__).resolve()), "open", str(root), "--foreground",
               "--wait", str(args.wait), "--lease", str(args.lease), "--grace", str(args.grace)]
        if args.unix:
            cmd.append("--unix")
        with (root / "viewer.log").open("w") as log:
            child = subprocess.Popen(cmd, start_new_session=True, stdin=subprocess.DEVNULL,
                                     stdout=subprocess.DEVNULL, stderr=log)
        until = time.monotonic() + 8
        while time.monotonic() < until and child.poll() is None:
            active = runtime(root)
            if active and active["pid"] == child.pid:
                report(root, args, active, True)
                return
            time.sleep(0.05)
        if child.poll() is None:
            child.terminate()
        reason = (root / "viewer.log").read_text()[-512:]
        raise ValueError(f"Cannot start viewer. {reason or 'Try open --foreground'}")


def main():
    os.umask(0o077)
    args = parse()
    command = args.command
    root = workspace(args.session, command in ("show", "publish", "put", "append"))
    if getattr(args, "follow", False):
        follow(root, args)
    elif command in ("show", "publish", "put", "append"):
        apply(root, args)
    if command in ("show", "open"):
        try:
            if args.foreground:
                if runtime(root):
                    raise ValueError("Viewer already running. Use status --link")
                serve(root, args, lambda active: report(root, args, active, True))
            else:
                launch(root, args)
        except (OSError, ValueError) as exc:
            if command != "show":
                raise
            raise ValueError(
                f"{exc}\nPublication saved in {root}. Check status and retry with open "
                "to reuse the saved revision."
            ) from exc
        return
    if command == "stop":
        with lock(root, "launch.lock"):
            if runtime(root):
                (root / "stop").touch()
                until = time.monotonic() + 5
                while runtime(root):
                    if time.monotonic() > until:
                        raise ValueError("Viewer is still stopping. Check status again.")
                    time.sleep(0.05)
    report(root, args, runtime(root), getattr(args, "link", False))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        sys.exit(f"web-present: {exc}")
