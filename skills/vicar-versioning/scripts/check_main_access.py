#!/usr/bin/env python3
"""Read the signed-in GitHub viewer's main-branch rules. Never attempts a push."""

import argparse
import json
import re
import subprocess
import sys

QUERY = """
query($owner: String!, $name: String!) {
  viewer { login }
  repository(owner: $owner, name: $name) {
    nameWithOwner url isArchived viewerPermission
    ref(qualifiedName: "refs/heads/main") {
      target { oid }
      refUpdateRule {
        viewerCanPush requiredApprovingReviewCount requiresCodeOwnerReviews
        requiresLinearHistory requiresSignatures requiredStatusCheckContexts
      }
      rules(first: 100) { nodes { type } pageInfo { hasNextPage } }
    }
  }
}
"""


def inspect(reply, repo, expected_main, patch):
    if reply.get("errors"):
        raise ValueError("GitHub returned incomplete permission data")
    viewer = reply["data"]["viewer"]["login"]
    project = reply["data"]["repository"]
    if project["nameWithOwner"].lower() != repo.lower():
        raise ValueError("repository identity changed")
    permission = project["viewerPermission"]
    print(f"GitHub account {viewer}, repository {project['url']}, role {permission}")
    main = project["ref"]
    if not main or not main["target"]:
        raise ValueError("main is missing or unavailable")
    oid = main["target"]["oid"]
    print(f"main {oid}")
    if expected_main and expected_main != oid:
        raise ValueError("main differs from the recorded base, reassess the plan")
    if project["isArchived"]:
        raise ValueError("repository is archived")
    if permission in ("READ", "TRIAGE"):
        return "account lacks repository write access"
    if permission not in ("WRITE", "MAINTAIN", "ADMIN"):
        raise ValueError("cannot establish repository write access")

    rules = main["rules"]
    if rules["pageInfo"]["hasNextPage"]:
        raise ValueError("more branch rules to inspect")
    types = {entry["type"] for entry in rules["nodes"]}
    print("Active main rules:", ", ".join(sorted(types)) or "none returned")
    protection = main["refUpdateRule"]
    if protection is not None:
        print("Viewer protection:", json.dumps(protection, sort_keys=True))
        if not protection["viewerCanPush"]:
            return "main protection denies direct pushes"
        if protection["requiredApprovingReviewCount"] or protection["requiresCodeOwnerReviews"]:
            return "review required on main"
        if protection["requiresLinearHistory"] and not patch:
            return "main disallows the proposed merge commit"
    if types & {"PULL_REQUEST", "UPDATE", "MERGE_QUEUE"}:
        return "main requires review, a queue or restricted updates"
    if "REQUIRED_LINEAR_HISTORY" in types and not patch:
        return "main disallows the proposed merge commit"
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", help="upstream OWNER/REPO, even when origin is a fork")
    parser.add_argument("--host", default="github.com")
    parser.add_argument("--base", help="expected full upstream main commit ID")
    parser.add_argument("--patch", action="store_true", help="single-parent direct patch")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", args.repo):
        parser.error("expected OWNER/REPO")
    owner, name = args.repo.split("/")
    result = subprocess.run(
        ["gh", "api", "--hostname", args.host, "graphql", "-f", "query=" + QUERY,
         "-f", "owner=" + owner, "-f", "name=" + name],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30,
    )
    if result.returncode:
        raise ValueError("GitHub query failed. Check gh auth status, host and repository access.")
    reason = inspect(json.loads(result.stdout), args.repo, args.base, args.patch)
    if reason:
        print(f"NO DIRECT MERGE: {reason}. Check the draft PR route.")
        return 2
    print("PREFLIGHT ONLY: verify remaining rules, tag permissions and Git push credentials.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.TimeoutExpired) as error:
        sys.exit(f"UNKNOWN: {error}")
