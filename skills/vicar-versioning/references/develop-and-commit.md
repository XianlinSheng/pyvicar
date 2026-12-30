# SOP-3. Develop and commit

## Before editing

If the request concerns an existing release PR or its release branch, follow [SOP-4B revisions](release-pr.md#revise-an-open-pr) instead. A review revision updates the proposed release section. Do not recreate a development note or start a new development cycle there.

1. Identify the branch, base, latest released contract, existing changes, outstanding operations and applicable guides. On main, route an explicit direct patch to [SOP-4](release.md). For ordinary work use [SOP-2](start-development.md) before editing. A generic “commit this” on main does not authorize moving changes, automatically creating a branch or releasing. On detached HEAD or an unfamiliar branch resolve the intended target first.
2. Inspect `DEVNOTE.md`, relevant released implementation and any independent plan. A missing note on an initialized branch may signal incomplete release preparation. Check [recovery](recovery.md) before [reconstructing outstanding entries](initialize.md#reconstruct-development-notes). Never assume a missing file means no outstanding work.
3. Check the [compatibility rules](background.md#bg-1-compatibility-and-version-selection). On an ordinary branch implement an additive alternative only when it fully satisfies the request. Otherwise explain the break, record the intended revision separately when within scope, and defer it. Keep independent compatible changes moving. Do not silently rename the branch, change scope, or promise a deferred feature as delivered.

## While developing

- Update implementation and [entries](background.md#bg-3-notes) together. Review notes on every change, including fixes, reversions and integration. Update the dependency panel for the effective pins. Test relevant usage and compatibility. Report unverified behavior.
- Keep edits unstaged unless staging or committing is requested. Do not create empty history or note churn.

## Before committing or pushing

1. Distinguish a request to commit, to push existing commits, or to do both. Review the exact intended content, including already staged files. Select only owned paths or hunks. Preserve unrelated staged and working changes. If isolation is uncertain, stop before touching the index and identify the overlapping changes.
2. Compare the **index against HEAD** and read the staged blobs, including README, releases, dev note, manifests and gitlinks. Ensure the staged code and descriptions correspond in both directions. For a partial commit include just the matching note hunks. Preserve the complete working note for later edits. If one entry mixes two changes and cannot be separated safely, stop and explain.
3. Verify the staged diff, scope, release history, documentation, dependency declarations and applicable tests against the exact candidate. A passing dirty-tree test alone is insufficient. Run the [snapshot check](background.md#bg-4-snapshot-checks). If no change remains, skip the commit. Record parent and reviewed tree (`git write-tree`) before committing.
4. Commit the reviewed index, respecting hooks and signing. Check actual parent(s), tree and branch after the command, even on error. If hooks changed content, inspect and revalidate. Never amend an unexplained commit. Verify remaining staged and unstaged work was preserved.
5. For an authorized development push verify the exact destination and outgoing commits, including branch scope and note consistency. Publish only the intended development ref from the verified tip, with implicit tag and submodule pushes disabled. Reject divergent history. Check the remote tip afterwards. If the commit already exists, retry only the outstanding push under [recovery rules](recovery.md).

## Integrating development work

Before a merge, cherry-pick, revert or replay, inspect the **resulting changes** against the receiving scope. Verify ownership and a clean starting point. Preserve the receiving identity, combine entries by feature, retain released main history, and reconcile actual dependency revisions. Use a reviewable integration such as a local `git merge --no-ff --no-commit` when an integration commit is appropriate. Verify both parents and the index before committing. A fast-forward must already satisfy the receiving branch invariants. Do not replay a sequence blindly, rewrite shared history, or auto-resolve semantic conflicts. Route integration **into main** through SOP-4.
