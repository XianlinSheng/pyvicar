# SOP-0. Initialize

1. Inspect root `AGENTS.md`, agent-specific guides and effective overrides, active local and remote branches, existing panels, history, tags and dependencies. Determine the authoritative remote, project name, root README path, active branches with intended versions or development identities, dependency versions and first release baseline. Collect missing details together. Do not infer consent from file names.
2. Reconcile each branch with [the conventions](background.md). Confirm ordinary versus major scope explicitly for each development branch. For a legacy branch outside the naming convention agree on a mapping or migration first. Do not rename branches or reinterpret prerelease tags automatically.
3. Before editing, pin the original main tip M and each committed development tip D. Verify the [baseline](#baseline-cases) and [reconstruct outstanding work](#reconstruct-development-notes) separately for each existing branch. Confirm one plan covering the baseline entry, proposed notes, any blocked branches, dependencies, initial tag if needed, guide imports and commit or publication scope. An explicit request already covering those choices suffices.
4. Start a [checkpoint](recovery.md) for multi-branch work or commits. Use clean worktrees. Prepare main first, then each approved branch from its own recorded tip. Keep implementation, dependency pins and unrelated work intact. Apply the agreed notes and update each README using that branch's actual dependencies. Never merge, rebase or cherry-pick just to initialize documentation.
5. Install the declaration below in the root guide on **each** branch. Complete an existing equivalent declaration in place. Inspect other effective agent guides for conflicts. Where needed, reference this single declaration using the client's supported import mechanism. For example, in a project using Claude Code, add `@AGENTS.md` to the root `CLAUDE.md` if it would otherwise shadow the guide. Preserve other instructions. Do not install global configuration or duplicate imports.
6. Review [snapshot consistency](background.md#bg-4-snapshot-checks), instructions and dependency pins per branch. Verify the diff contains only approved setup changes. Apply only the confirmed commit and publication scope. Record each completed branch independently. On resume reuse verified setup commits and entries. If a tip advanced beyond the recorded work, recompute the affected comparison before continuing. Report completed, pending and blocked branches, repaired declarations and any uncommitted or unpublished work.

## Missing release history

Preserve existing release sections. Backfilling earlier releases is optional. When history is missing, agree on the current released version and seed just that section in `RELEASE.md`. An existing release at 1.2.3 could start with this entry.

```markdown
# Release Notes

## 1.2.3

- ViCar Versioning tracking begins with this release.
```

Use the same verified release history on active development branches. This records what shipped, even when a branch lacks a later main change. Reconcile any branch-specific entries before replacing them. Preserve unexplained content for review, including a stray `DEVNOTE.md` on main. Do not fabricate earlier features, create historical tags, bump the version or treat unreleased main changes as released.

## Reconstruct development notes

Reconstruction is required for an ongoing branch without a complete `DEVNOTE.md`. Work from committed snapshots. Keep uncommitted edits separate and report them for review under [SOP-3](develop-and-commit.md).

1. Run `git merge-base --all "$M" "$D"`. Use the unique common ancestor B. If history is shallow, obtain sufficient history when possible and retry. If the base is missing or ambiguous, pause that branch until its history or comparison point is established.
2. Inspect both sides independently. Use `git diff --find-renames "$B" "$D"` for candidate development changes and `git diff --find-renames "$B" "$M"` for changes on main. Review `git log --left-right --cherry-mark --oneline "$M...$D"` for context. A tip-to-tip diff alone can make a main-only addition look like a development removal.
3. Verify effective behavior from implementation, tests and usage. Exclude main-only work, reverted changes and equivalent work already shipped, including squash merges and cherry-picks. For overlap, compare the remaining effect with the released contract. If both branches added the same API but development extends it, describe only the extension. Do not infer equivalence from commit messages or patch matches alone.
4. Consolidate the remaining user-visible changes into [usage entries](background.md#bg-3-notes). Keep accurate existing entries, revise stale ones and avoid duplicates. An empty tracked note is valid only after verifying no user-visible difference remains. Record the reason in the report.
5. Pause the affected branch on conflicting evidence, uncertain usage, or a breaking change on an ordinary branch. Explain the specific incompatibility and resolve scope or migration with the user before marking it initialized. Do not silently change its type or discard work. Continue other independently approved branches if the shared baseline is sound.

## Baseline cases

- **Existing released version** — preserve its original tag. Verify the tag peels to the intended released commit and lies on main's first-parent history. Allow only reviewed administration since that point. Never silently bless implementation changes under an existing number.
- **No baseline tag** — identify the exact released snapshot and version with the user. For a genuinely new repository agree on the initial content, version and first main commit explicitly. Tag a baseline only when approved, with matching README, release notes and verified dependencies. Use the atomic publication rules in [SOP-4](release.md) for a new main release. For an unborn remote require main and the tag to be absent. Stop on unexpected existing refs.
- **Administrative exception** — updates solely to guides and onboarding metadata may advance main without a version bump or moving its tag. Verify every intervening diff against this narrow exception in subsequent procedures. Keep executable code, dependency pins, usage changes and unrelated edits out of administration. Stop if the distinction is unclear.

## Repository declaration

Place this block directly in root `AGENTS.md` so it works even when the skill is missing.

```markdown
<!-- vicar-versioning:begin -->
## ViCar Versioning

This repository follows the ViCar Versioning Standard.

Before any project modification or Git operation that creates, rewrites,
integrates or publishes project history, load the vicar-versioning skill
and follow its applicable procedures. It is maintained at
XianlinSheng/pyvicar/skills/vicar-versioning. Without native skill
discovery, read SKILL.md and the relevant references directly.

If the skill or required instructions cannot be accessed, refuse all
project changes, including code, tests, configuration, dependency,
documentation and generated file edits. Refuse commits, amendments,
merges (even fast-forward), pulls, rebases, cherry-picks, reverts,
patch application, history rewrites, branch or tag changes and pushes.
This includes indirect operations through scripts, APIs and hosted PRs.
Limit work to read-only inspection, analysis and discussion. Explain
what is missing and where the skill can be found.
<!-- vicar-versioning:end -->
```
