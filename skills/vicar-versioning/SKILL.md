---
name: vicar-versioning
description: Apply ViCar Versioning before changes, commits, owner merges, draft release PRs, review revisions and tagging in repositories explicitly marked in root AGENTS.md. Also use for explicit requests to initialize, audit, repair or revoke ViCar Versioning. Do not infer adoption from SemVer tags, notes or branch names.
---

# ViCar Versioning

Maintained in [XianlinSheng/pyvicar](https://github.com/XianlinSheng/pyvicar) under `skills/vicar-versioning/`. Make changes in that repository and refresh installed copies from it.

## Scope and routing

Inspect the target repository's root `AGENTS.md` first. Only an explicit declaration opts a repository in. Ordinary work in an unmarked repository follows its own conventions. An explicit initialization, audit, repair or revocation can start from an absent or partial declaration. Recheck in each repository and after switching branches. A missing declaration on one active branch of a known managed project is a discrepancy to resolve before editing there.

Read [the conventions](references/background.md) before changes. Read the applicable procedure **before** acting. Use [recovery](references/recovery.md) before multi-step Git operations and on cancellation, failure, interruption or evidence of unfinished work.

| Request or situation | Procedure |
|---|---|
| Adopt the standard or repair incomplete setup | [SOP-0 Initialize](references/initialize.md) |
| Remove enforcement | [SOP-1 Revoke](references/revoke.md) |
| Start a branch, including ordinary implementation requested on main | [SOP-2 Start development](references/start-development.md) |
| Edit anything, review notes, commit, push development work or integrate into development | [SOP-3 Develop and commit](references/develop-and-commit.md) |
| Release a development branch or explicitly patch main | [SOP-4 Choose owner merge or draft pull request](references/release.md) |
| Revise a release pull request (PR), resume its creation or finish a merged PR as owner | [SOP-4B Release PRs](references/release-pr.md) |

## Standing decisions

- Project modifications require this skill. Keep the missing-skill rule in the repository guide itself using the [declaration](references/initialize.md#repository-declaration). If applicable instructions cannot be loaded, limit work to read-only analysis and report what is missing.
- Recognize `dev-major-*` before `dev-*`. Confirm the type at branch creation. Only major development permits breaking **released** behavior. Check scope before coding and again on integration. Defer incompatible work outside that scope.
- Update `DEVNOTE.md` and dependency declarations alongside implementation. Review the **staged snapshot** before committing. An edit request alone authorizes no commit or push except the initialization commit of a confirmed SOP-2 plan.
- Ask which release route to use first unless already specified. An owner merge publishes main and the version tag together. A contributor submits only a draft PR. Its release branch stays available for revisions. A plain commit or push request on main never implies a release. Direct corrections require `commit a patch on main`. Administration is separate.
- Apply these rules to indirect actions, including hooks, scripts, host APIs and PR merges. Never use a different tool to evade a check. Keep unrelated work, history, protections and signing policies intact.
- Inspect branch, HEAD, worktrees, index, unstaged/untracked paths and pending Git operations before changes. Do not silently stash, overwrite, clean, reset, rewrite history, bypass checks or discard conflicts. Stop on uncertain ownership or overlapping work that cannot be isolated.
- **Guide a first-time GitHub user at every handoff, across all SOPs.** Say what happened, what is local or on GitHub, which checks passed or remain, who acts next, and exactly what to click or reply. Include the actual result link when available. Explain unfamiliar terms and give one concrete next action at a blocker. If finished, say explicitly that nothing else is required. Never report success from an exit code alone. Follow the [handoff examples](references/handoffs.md).
