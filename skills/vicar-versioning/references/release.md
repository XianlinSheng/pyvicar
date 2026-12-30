# SOP-4. Release

## 1. Choose the route first

For a new release pull, ask this before preparing changes unless the user already explicitly chose a route.

> Do you want an **owner merge** (publish directly to main and tag the version now) or a **non-owner pull request** (open a draft on GitHub for the owner to review)? If you’re unsure, I can check your access and recommend a route.

These are workflow choices. A maintainer can choose review even with write access. Do not infer consent from ownership or permissions. The explicit direct patch command selects the owner path. Honor explicit local-only work without contacting GitHub. For an existing release PR, route directly to [SOP-4B](release-pr.md).

| Route | Destination | Finish |
|---|---|---|
| Owner main-merge | Only upstream `main` and `vX.Y.Z` | Verify both, sync local main, remove local temporary branch and worktree, give result link |
| Contributor draft PR | Only a dedicated release branch on a writable remote, possibly a fork | Verify the draft, link it and stop. No main update, local or remote tag, or automatic review submission |

A draft pull request proposes code changes. A GitHub Release draft is a different operation and requires its own request.

## 2. Check GitHub access

Identify the upstream repository that owns main separately from the contributor's push target. Verify account, host, fetch and push URLs. Do not assume `origin` is upstream. Read M, the full upstream main commit ID, from `git ls-remote --refs "$REMOTE" refs/heads/main`. Use [check_main_access.py](../scripts/check_main_access.py) on the upstream for **either** route. Set `SKILL` to this skill's absolute path, `HOST` to the host without a scheme and `UPSTREAM` to `OWNER/REPO`. Add `--patch` only for a direct single-parent patch.

```sh
python3 "$SKILL/scripts/check_main_access.py" "$UPSTREAM" --host "$HOST" --base "$M"
```

- This read-only query checks the signed-in GitHub identity, repository permission, [viewer-specific branch protection](https://docs.github.com/en/graphql/reference/git#refupdaterule) and active main rules. An equivalent authenticated API is fine. Do not make a test commit or push changes to test permissions.
- **NO DIRECT MERGE** means use PR review. **UNKNOWN** means verify the missing information or explain how to sign in. Neither authorizes direct publication. For an owner request that cannot proceed, explain why and offer a draft PR. Wait for the user to switch routes. A contributor only needs verified access to read upstream, submit a draft and push their own release branch.
- **PREFLIGHT ONLY** still requires checking applicable signatures, required checks, linear history, tag rules and the actual Git push identity. Git credentials can differ from the GitHub CLI account. Recheck at publication. Never bypass protections. If a different host is used, use its equivalent permission checks.

## 3. Inspect and authorize

1. Start with [recovery](recovery.md). Reconcile unfinished candidates before computing a new version. Identify the authoritative remote and exact push destination. Check for multiple push URLs, mirroring, extra refspecs, automatic pushes and branch protections. Require a single known push destination for each operation. Use fresh remote observations, fetch missing objects and pin full IDs. Stop on insufficient history or unexplained local main commits. For an explicitly local-only release substitute local main and local tags and omit remote steps.
2. Record original main M, its displayed version, current tag and source. Use the [baseline check](background.md#bg-4-snapshot-checks). Verify that the previous tag peels to M or a verified [administrative baseline](initialize.md#baseline-cases) on its first-parent line. Inspect every intervening diff. Verify the version section, panel, prior history, lack of a dev note and all dependencies. Resolve disagreement before releasing.
3. Select one path.
   - **Development release.** Pin the committed development tip D and record its remote counterpart separately. Require all intended changes committed and tested. Do not sweep uncommitted work into a release. Stop if D is already contained in M, there is no shared history, or pending remote development work is missing and its intended scope is unclear. Review both sides since their common base and the expected integrated outcome. Exclude work already released. Check the source branch type against the latest released contract.
   - **Direct patch.** Require the user command `commit a patch on main` for this specific correction. An ordinary “commit” never qualifies. Verify the defect against M. Only compatible fixes and corresponding notes, tests and panel updates are eligible. Route additions or breaks through development. This command authorizes the patch increment and publication unless the user limits scope. If changes are mixed or the target is ambiguous, stop and isolate the intended correction first.
4. Derive V from [the effective changes](background.md#bg-1-compatibility-and-version-selection). Check exact local and remote tag availability. A preexisting tag requires recovery or investigation. Never pick a larger number just to avoid collision.
5. For development, present the route, main and source branches, old and proposed version, compatibility, notes, dependencies, tests and destination. For owners include the tag and local cleanup. For PRs resolve the [writable head branch](release-pr.md#choose-the-release-branch) and explain the owner will merge and tag later. Preserve remote development in both. Confirm the plan before changing history. Record the route, M, D and destinations. Recheck after waiting. Respect any local-only or preparation-only limit.

## 4. Prepare an isolated candidate

- For owners create a unique **local-only** temporary branch (e.g. `vicar-tmp/1.3.0-<unique>`) in a clean worktree at M, with no upstream. Never publish this branch. For contributors instead create the dedicated PR release branch at M in a clean worktree. Record the branch and worktree. Keep real main and development refs unchanged during preparation. For a direct patch already present as authorized edits on cleanly based local main at M, work there only if the entire change is understood, isolated and approved. Otherwise use the separate worktree and preserve originals. Do not apply a fix twice.
- For development, from the candidate at M run `git merge --no-ff --no-commit "$D"`. Verify HEAD is still M and MERGE_HEAD is exactly D. This forces a reviewable merge even when a fast-forward was possible. On resume with these exact parents, inspect the pending merge instead of starting a second one. Do not commit a separate merge or push the source branch. If already integrated or an unexpected merge state appears, reassess.
- Keep main's released history and corrections, apply the effective dev work, and preserve applicable guides and the independent feature plan. Resolve the project identity line deterministically to V and reconcile the dependency lines from actual pins. Do not take an entire side of the README. Preserve unrelated content. Stop on ambiguous implementation, note or dependency conflicts.
- For a direct patch apply only the specific correction, add regression coverage where feasible and verify the fix. No dev note is required.
- Re-evaluate the integrated behavior against M. If another branch already shipped a feature, classify the remaining difference against its released behavior. Replan and reconfirm any change of version, scope or material release content. Reject a net-empty release.
- Set the README panel to V. Insert exactly one new `## V` section into `RELEASE.md`, consolidating the final entries or describing the patch. Retain all older sections. Remove `DEVNOTE.md` from the candidate after conversion. Check every dependency is released and pinned consistently.
- During a merge the incoming note may already be staged, so plain `git rm` can fail. In the **isolated candidate only**, after verifying M lacks the note, the note is unchanged from D and its entries are accounted for, use `git restore --source="$M" --staged --worktree -- DEVNOTE.md`. Preserve any unexpected edits and investigate them. Never remove the note from the source branch.

## 5. Verify and commit

1. Stage only the reviewed result. Verify no unresolved paths, check the complete diff from M, docs, agent declaration and dependencies. Run required tests against the actual candidate. Check the [index snapshot](background.md#bg-4-snapshot-checks) with `--base "$M" --bump "$BUMP"`. Record the reviewed tree and expected parents.
2. Commit once. Verify the resulting R matches the reviewed tree and has exactly parents M then D for development, or M alone for a patch. Re-run the snapshot check at R. If hooks or tests changed files, inspect and revalidate. Stop on unexplained changes.
3. For preparation-only requests, stop before any tagging or publication. For contributors, [create the draft](release-pr.md#create-the-draft) now and end this invocation at the verified draft and user instructions. Only owners continue below.

## SOP-4A. Owner merge and tag

The candidate R already contains the merge. Integrate it into main by fast-forward with the tag in the same publication. Do not open a PR, push the temporary branch or create a second merge commit.

Recheck target refs. Create `v$V` at R using repository tag/signing conventions. Capture raw T with `git rev-parse "refs/tags/v$V"` and verify its peeled commit is R. Check the committed snapshot with `--tag`. Checkpoint before publishing. If interrupted after commit, continue from R, never from a new version calculation.

### Publish and reconcile

Refresh remote state using the [read-only publication check](recovery.md#read-only-publication-check) and check the [publication table](recovery.md#release-publication-table). Verify source and approvals still hold, local tag is unchanged, M is R's first parent and main has not diverged. Use only pinned IDs and explicit destinations. For a verified normal fast-forward on a single non-mirror remote, dry-run the exact pair first. Check the output contains only the intended main and tag updates. A dry run can detect credential or transport failures but cannot prove server acceptance. If clean and still authorized, run the real atomic push once.

```sh
git -c push.followTags=false push --dry-run --atomic --recurse-submodules=no "$REMOTE" \
  "$R:refs/heads/main" "$T:refs/tags/v$V"
```

```sh
git -c push.followTags=false push --atomic --recurse-submodules=no "$REMOTE" \
  "$R:refs/heads/main" "$T:refs/tags/v$V"
```

Do not use broad pushes, force updates, sequential fallback or automatic PR merges. If policy prevents atomic publication, keep the candidate and report the exact blocker. Inspect both remote refs after **any** result. If the hosting service has already merged a different commit, stop and reconcile its actual tree, ancestry and tag. Never assume the prepared ID was published.

### Finish the owner merge

1. After verified publication, fast-forward a clean local main to R only when its original tip and ancestry still permit it. If main has since advanced, preserve the later history. For an explicitly local release verify local main and tag instead. A local sync failure is pending cleanup, never a reason to republish.
2. Keep the remote development branch untouched. Verify its tip and report independent changes. Switch away from a local source branch only if safe. Remove it with normal merged-branch deletion only if cleanup was included, it is still exactly D, fully merged, clean and unused elsewhere. Leave it when normal deletion refuses. Preserve unresolved candidates.
3. **Clean up any temporary branch** after verifying R is integrated locally. From the clean local main worktree, verify the recorded temporary ref still equals R, its worktree has no extra work, and `git merge-base --is-ancestor "$R" main` succeeds. Run `git worktree remove "$TEMP_PATH"` then `git branch -d -- "$TEMP_BRANCH"`. Verify both are gone and the temporary ref is absent upstream. If cleanup is interrupted, skip verified completed steps. If unsafe, leave the candidate intact and explain what remains. Never force deletion.
4. Use the [owner handoff](handoffs.md). Include the verified commit link, version and tag, test status and any remaining actions. Close the record when finished.
