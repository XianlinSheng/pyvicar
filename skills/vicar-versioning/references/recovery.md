# Recovery and retry policy

## Checkpoint before mutation

For multi-step Git work keep a small local record outside tracked files, e.g. under `git rev-parse --git-common-dir` in `vicar-versioning/`. Resolve the path before switching directories. Use a separate record per operation. Check for other worktrees and overlapping active records first. Never run concurrent operations on the same refs. Never store credentials.

Record the operation, phase, target repository and remote name, branch/worktree names, original full local and observed remote object IDs (including absent refs), allowed changes, confirmed scope and version, and intended destinations. Record the reviewed tree and expected parents **before** committing. Record resulting commit and tag object IDs, test status and cleanup as they become known. Save before publication. Update atomically via a temporary file and rename. Keep unfinished records and report their locations. A record is evidence to check, never authorization.

Record the chosen release route. For a PR, track upstream and head repositories separately, PR number, URL, draft state, exact base and head IDs and any revision awaiting verification. Distinguish branch push, PR creation and each revision push. A verified draft completes the contributor request. Keep its identity for future revisions without blocking unrelated development.

On restart inspect real refs, worktrees, pending Git operations, index, working changes, staged tree, parents and remote state **before** choosing a step. Find a commit made across a crash boundary by its exact parents and reviewed tree at the intended ref. Verify author, content and operation context. Never rely on the message alone. If the record is missing or ambiguous, reconstruct only provable facts. Do not assume the previous attempt failed.

## Decisions

| Observation | Decision |
|---|---|
| Inspection, fetch or equivalent read failed transiently | Retry once. If unavailable, report which checks remain. |
| Intended branch, panel, note section, commit or tag already exists exactly as planned | Verify and skip it. Continue with the first missing step. No second bump or empty commit. |
| Known local change incomplete, original inputs unchanged | Finish only missing owned edits. Revalidate before continuing. |
| Commit command failed or session stopped | Inspect HEAD, tree, parents, index and operation state first. If created, reuse it. If absent, retry only after fixing the specific cause and rechecking the candidate. |
| Test, hook or signature failed | Fix an understood in-scope cause and rerun affected checks. Otherwise stop. No bypass or blind retry. |
| Push timed out or connection dropped | Query the actual push destination. Follow the owner publication table or [PR recovery](release-pr.md#resume-without-duplicating-work) for the chosen route, even if tracking refs appear current. |
| Relevant main, source, tag, dependency or compatibility assumptions changed | Invalidate the plan. Preserve previous candidates. Recompute from verified inputs and obtain fresh confirmation if the release or scope changed. |
| Unowned operation, ambiguous edits, wrong tag, unknown dependency, policy blocking this route, unsupported atomic owner push, semantic conflict or inconsistent result | Stop the affected operation. Explain the problem and next safe action. Never guess, force, split owner publication or bypass protection. |
| Cleanup failed after verified publication | Report release success and pending cleanup separately. Retry only safe cleanup. |

**Bounded retries.** Allow one automatic retry per transient failure with verified unchanged preconditions. No looping, repeating a permanent failure or retrying after cancellation. Treat any new external mutation as requiring the original authorization to remain in scope.

## Release publication table

Only for direct owner publication of main and tag. Never use this table to infer the state of a contributor PR or repeat a completed GitHub merge.

Use full IDs. M is original remote main, R the release commit, T the raw local tag object ID (may differ from R for an annotated tag). Verify locally that T peels to R. Query both exact refs together with `git ls-remote --refs` against the verified **push** endpoint. A failed query proves neither absence nor success.

| Remote main | Remote version tag | Action |
|---|---|---|
| M | Absent | Eligible for the original atomic push only if all other preconditions still hold. |
| R | T | Published. Verify and finish local synchronization only. |
| Later tip | T | Fetch and verify R is on its first-parent history. If so, already published and superseded. Never push R again. |
| Any other combination | Any | Stop. A partial pair, tag collision, lost main, rewritten history or concurrent advance needs investigation. |

For a first-ever publication M may be recorded as absent. For a single development push compare its destination to the original and intended tips in the same way. When a tag appeared across a local crash boundary, verify the exact target, tag metadata, signing policy and ownership before adopting it. Never delete a conflicting tag.

## Cancellation

Stop new work. If a command might have published, reconcile read-only before reporting where possible. If explicitly told to stop immediately, leave uncertainty recorded. Preserve user edits, commits, tags, candidates and unrelated Git operations. Only abort an operation you started when its clean starting point and lack of intervening edits are proven and cancellation permits cleanup. Never rewind published history. Report last verified step, remaining state and safe resume point. A later resume requires renewed user intent.

## Read-only publication check

For an ordinary release on a named remote with matching fetch and push URLs, use [check_publication.py](../scripts/check_publication.py) before pushing and after any uncertain result. Supply recorded full IDs, never recalculated expectations. Omit `--source "$D"` for a direct patch.

```sh
python3 -B "$SKILL/scripts/check_publication.py" "$REMOTE" "$V" "$M" "$R" "$T" --source "$D"
```

Exit 0 means both refs match. Exit 2 with **UNPUBLISHED** means the original pair is unchanged. Any other output, including argument or connectivity errors, requires investigation. The script never pushes. For a new repository, separate push endpoint or unavailable tooling, verify the table directly. Do not infer permission to push from an exit code.
