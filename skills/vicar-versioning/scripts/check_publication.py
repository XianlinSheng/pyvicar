#!/usr/bin/env python3
"""Reconcile one normal ViCar publication. Reads refs only. Never retries or pushes."""

import argparse
import re
import subprocess
import sys

from check_snapshot import VERSION, commit, git, require


def inspect(args):
    remote = args.remote
    require(re.fullmatch(VERSION, args.version), "expected numeric X.Y.Z")
    require(not remote.startswith("-") and remote in git("remote").decode().splitlines(),
            "specify one configured remote name")
    urls = git("remote", "get-url", "--all", remote).splitlines()
    pushes = git("remote", "get-url", "--push", "--all", remote).splitlines()
    require(len(urls) == 1 and pushes == urls,
            "multiple or distinct URLs, check the exact push endpoint manually")

    tag = "refs/tags/v" + args.version
    main = "refs/heads/main"
    release = args.release
    require(commit(release) == release, "expected full release commit ID")
    expected = [args.base] + ([args.source] if args.source else [])
    actual = git("rev-list", "--parents", "-1", release).decode().split()[1:]
    require(expected == actual, "release parents differ from the checkpoint")
    require(git("rev-parse", "--verify", tag).decode().strip() == args.tag_object,
            "local tag differs from the recorded raw ID")
    require(commit(args.tag_object) == release, "tag does not peel to release")

    # Suppress remote diagnostics here because they may contain credentials.
    result = subprocess.run(
        ["git", "ls-remote", "--refs", remote, main, tag],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )
    require(result.returncode == 0, "cannot verify remote refs")
    refs = {}
    for line in result.stdout.decode().splitlines():
        oid, ref = line.split()
        require(ref in (main, tag) and ref not in refs, "ambiguous remote result")
        refs[ref] = oid
    tip = refs.get(main)
    target = refs.get(tag)
    if tip == release and target == args.tag_object:
        print("PUBLISHED: both refs match. Do not push again.")
        return 0
    if tip == args.base and target is None:
        print("UNPUBLISHED: original pair intact. Recheck approvals and preconditions.")
        return 2
    if tip and target == args.tag_object:
        print("REVIEW: check first-parent history for a later release. Do not push.")
        return 1
    raise ValueError(f"unexpected remote pair: main={tip}, tag={target}. Do not push.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("remote")
    parser.add_argument("version")
    parser.add_argument("base", help="original main commit ID")
    parser.add_argument("release", help="release commit ID")
    parser.add_argument("tag_object", help="raw local tag object ID")
    parser.add_argument("--source", help="development tip ID, omit for a direct patch")
    try:
        sys.exit(inspect(parser.parse_args()))
    except (OSError, ValueError) as error:
        sys.exit(f"STOP: {error}")
