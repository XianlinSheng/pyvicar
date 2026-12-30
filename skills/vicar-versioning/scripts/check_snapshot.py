#!/usr/bin/env python3
"""Read a ViCar index or commit without consulting the working files or any remote."""

import argparse
import re
import subprocess
import sys

NUMBER = r"(?:0|[1-9][0-9]*)"
VERSION = rf"{NUMBER}\.{NUMBER}\.{NUMBER}"
HEADING = re.compile(rf"^## ({VERSION})[ \t]*$", re.M)
PANEL = re.compile(r"^[ \t]*<pre>[ \t]*\n(.*?)^[ \t]*</pre>[ \t]*$", re.M | re.S)
NOTES = "RELEASE.md"
DEV = "DEVNOTE.md"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(*args):
    result = subprocess.run(
        ["git", "--no-replace-objects", "--literal-pathspecs", *args],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace").strip()
                         or f"git {args[0]} failed")
    return result.stdout


def commit(ref):
    return git("rev-parse", "--verify", "--end-of-options",
               ref + "^{commit}").decode().strip()


def files(at, paths):
    """Read only regular blobs. An unmerged index cannot be a candidate."""
    if at:
        listing = git("ls-tree", "-z", at, "--", *paths)
    else:
        require(not git("ls-files", "-u", "-z"), "index has unresolved paths")
        listing = git("ls-files", "-s", "-z", "--", *paths)
    result = {}
    for record in listing.split(b"\0"):
        if not record:
            continue
        meta, path = record.split(b"\t", 1)
        name = path.decode()
        mode, second, third = meta.split()
        require(name in paths and mode in (b"100644", b"100755"),
                f"{name} must be a regular file")
        oid = third if at else second
        result[name] = git("cat-file", "blob", oid.decode()).decode("utf-8-sig").replace("\r\n", "\n")
    for path in paths:
        require(path == DEV or path in result, f"missing {path}")
    return result


def outside_fences(text):
    """Skip Markdown examples while preserving offsets for history comparisons."""
    visible = []
    fence = None
    for line in text.splitlines(keepends=True):
        if fence:
            if re.fullmatch(r" {0,3}" + fence + r"[ \t]*", line.rstrip("\n")):
                fence = None
        else:
            marker = re.match(r" {0,3}(`{3,}|~{3,})", line)
            if not marker:
                visible.append(line)
                continue
            run = marker[1]
            fence = run[0] + "{%d,}" % len(run)
        visible.append("~" * (len(line) - 1) + "\n")
    return "".join(visible)


def identity(text, project):
    blocks = []
    for block in PANEL.findall(outside_fences(text)):
        lines = [line.strip() for line in block.strip().splitlines()]
        if lines and lines[0].startswith(project + "-"):
            blocks.append(lines)
    require(len(blocks) == 1, f"expected one <pre> panel for {project}")
    first, *externals = blocks[0]
    require(len(set(externals)) == len(externals), "duplicate External line")
    for line in externals:
        require(re.fullmatch(r"External: [^\s]+-[^\s]+", line),
                f"malformed dependency line {line!r}")
    return first[len(project) + 1:]


def sections(text):
    matches = [(m[1], m.start()) for m in HEADING.finditer(outside_fences(text))]
    require(matches, f"{NOTES} needs a numeric ## version section")
    versions = [version for version, _ in matches]
    require(len(set(versions)) == len(versions), "duplicate release section")
    numbers = [tuple(map(int, v.split("."))) for v in versions]
    require(numbers == sorted(numbers, reverse=True), "release sections out of order")
    end = matches[1][1] if len(matches) > 1 else len(text)
    require("".join(text[matches[0][1]:end].splitlines()[1:]).strip(),
            "empty newest release section")
    return matches


def check_baseline(at, version, readme):
    """Reject any intervening non-administrative path, even if later reverted."""
    tag = commit("refs/tags/v" + version)
    if tag == at:
        return
    allowed = {readme, NOTES, "AGENTS.md", "CLAUDE.md", "GEMINI.md",
               ".github/copilot-instructions.md", ".claude/CLAUDE.md"}
    tip = at
    while tip != tag:
        parents = git("rev-list", "--parents", "-1", tip).decode().split()[1:]
        require(len(parents) == 1, "baseline tag is missing from the direct administrative chain")
        paths = git("diff", "--no-renames", "--name-only", "-z", parents[0], tip).split(b"\0")
        changed = {path.decode() for path in paths if path}
        require(changed and changed <= allowed,
                f"unverified changes after release at {tip}: {sorted(changed)}")
        print(f"REVIEW administrative diff {tip}: {sorted(changed)}")
        tip = parents[0]
    print("Manual review required for every intervening diff, including pins and usage.")


def check(args):
    require(not git("rev-parse", "--show-prefix").strip(), "run from repository root")
    require(args.readme and "/" not in args.readme and args.readme not in (DEV, NOTES, ".", ".."),
            "use a root README filename")
    paths = (args.readme, NOTES, DEV)
    at = commit(args.at) if args.at else None
    data = files(at, paths)
    current = identity(data[args.readme], args.project)
    entries = sections(data[NOTES])
    if args.kind == "dev":
        require(not (args.base or args.bump or args.tag or args.baseline),
                "base, bump and tag checks require release mode")
        require(re.fullmatch(r"dev-(?!major-$).+", args.target), "expected a dev branch")
        git("check-ref-format", "refs/heads/" + args.target)
        require(not re.fullmatch(VERSION, args.target[4:]), "numeric development identity")
        require(current == args.target[4:], "README development identity mismatch")
        require(DEV in data, f"missing {DEV}")
        return

    require(re.fullmatch(VERSION, args.target), "expected X.Y.Z without v or suffix")
    require(current == args.target == entries[0][0], "README, newest section and version must agree")
    require(DEV not in data, f"{DEV} present in release")
    require(bool(args.base) == bool(args.bump), "supply both --base and --bump")
    if args.base:
        old = files(commit(args.base), paths)
        previous = identity(old[args.readme], args.project)
        prior = sections(old[NOTES])
        require(previous == prior[0][0] and DEV not in old, "inconsistent main baseline")
        parts = list(map(int, previous.split(".")))
        index = ("major", "minor", "patch").index(args.bump)
        parts[index] += 1
        parts[index + 1:] = [0] * (2 - index)
        expected = ".".join(map(str, parts))
        require(current == expected, f"expected {expected} for {args.bump} from {previous}")
        require(len(entries) == len(prior) + 1 and
                data[NOTES][entries[1][1]:].rstrip("\n") == old[NOTES][prior[0][1]:].rstrip("\n"),
                "previous release sections changed")
    if args.tag or args.baseline:
        require(at, "specify --at for tag checks")
        if args.tag:
            require(commit("refs/tags/v" + current) == at, "tag points to another commit")
        else:
            check_baseline(at, current, args.readme)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("dev", "release"))
    parser.add_argument("project")
    parser.add_argument("target", help="development branch name or numeric release version")
    parser.add_argument("--readme", default="README.md")
    parser.add_argument("--at", help="commit to inspect (default: staged index)")
    parser.add_argument("--base", help="previous main for release comparison")
    parser.add_argument("--bump", choices=("major", "minor", "patch"))
    tags = parser.add_mutually_exclusive_group()
    tags.add_argument("--tag", action="store_true", help="require exact local tag target")
    tags.add_argument("--baseline", action="store_true", help="screen for administration after local tag")
    args = parser.parse_args()
    try:
        check(args)
    except (OSError, ValueError) as error:
        print(f"STOP: {error}", file=sys.stderr)
        return 1
    print(f"Structural checks passed for {args.target} at {args.at or 'index'}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
