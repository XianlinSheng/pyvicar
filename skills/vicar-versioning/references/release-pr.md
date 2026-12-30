# SOP-4B. Contributor draft and review revisions

A pull request (PR) asks the upstream owner to merge a specific branch into main. The **head** is the contributor's release branch. The **base** is upstream main. Treat the proposed version as provisional until the owner publishes the tag.

## Choose the release branch

1. For a new request begin with [SOP-4](release.md). Verify the GitHub account, upstream, ability to open drafts, and a writable repository in the same fork network. Use a contributor branch in the upstream project if allowed, otherwise a confirmed writable fork. Do not automatically create a fork, expose private code or assume a remote by name. For missing access give [specific instructions](handoffs.md).
2. Choose a unique, valid branch such as `release/renderer-<short-source-id>` and verify it is unused locally and remotely. Keep the name stable across revisions and version changes. Record the host, upstream repository, base branch and ID M, source branch, scope and ID D, head repository, remote and branch. Check for existing PRs from that head to upstream main, including closed ones. Reconcile an existing operation before creating anything.
3. Return to the [shared release procedure](release.md) for plan confirmation, isolated integration, tests, release documentation and candidate R. Stop before owner tagging. Both the source development branch and main must remain unchanged by the contributor.

## Create the draft

1. Verify the Git push URL maps to the selected head repository, has no mirroring, and that the named branch is still unused or belongs to this checkpoint. Recheck upstream main, proposed version availability, scope and head access. Push only the recorded release commit to the designated release branch. Verify the exact remote ref before creating the PR.

```sh
git -c push.followTags=false push --recurse-submodules=no "$HEAD_REMOTE" \
  "$R:refs/heads/$RELEASE_BRANCH"
```

2. Prepare a short title and body in the repository's PR template. Include proposed version, actual changes from the new release section, usage or migration, dependencies, tests and remaining review needs. Make owner responsibility for merging and tagging the final main commit clear. Leave out credentials, local paths and raw checkpoint data.
3. Search again for a matching PR. Use the explicit upstream repository and head to avoid implicit fork creation or extra pushes. For GitHub CLI, `UPSTREAM` is `OWNER/REPO` (qualify with host for Enterprise). Set `HEAD_SPEC` to the release branch in the same repo, or `username:release-branch` for a personal fork. For unsupported organization-fork syntax use an equivalent draft-capable API with explicit head repository. Never fall back to a ready PR.

```sh
gh pr create --repo "$UPSTREAM" --base main --head "$HEAD_SPEC" \
  --draft --title "$TITLE" --body-file "$BODY_FILE"
```

4. Record the returned number and URL. [Verify the PR](#verify-the-pr) is open, a draft, targets the correct repository and main, and has the exact head repository, branch and commit R. Check that the base is still current. If there is a race, report the existing PR and reconcile before further changes.
5. **Stop at the draft.** Keep the release branch for revisions. Do not mark ready, request review, merge, tag, publish a GitHub Release, delete either remote branch or wait in a loop. Provide the [draft handoff](handoffs.md). Keep the PR identity and last verified head for later requests.

## Verify the PR

Use the upstream API and PR number, even for a fork. With GitHub CLI set `REPO` to upstream `OWNER/REPO`, and `HOST` to the verified host. Reuse this check after creation, before and after revisions and on resume.

```sh
gh api --hostname "$HOST" "repos/$REPO/pulls/$NUMBER" \
  --jq '{url: .html_url, state, draft, merged, baseRepo: .base.repo.full_name, base: .base.ref, baseID: .base.sha, headRepo: .head.repo.full_name, head: .head.ref, headID: .head.sha}'
```

If the number is unknown, search all states before retrying creation. Match the exact repositories, branch names and base. A title or version alone is insufficient.

```sh
gh api --hostname "$HOST" --method GET --paginate "repos/$REPO/pulls" \
  -f state=all -f base=main -f head="$HEAD_OWNER:$RELEASE_BRANCH" \
  --jq '.[] | [.number, .html_url, .state, .head.repo.full_name, .head.ref, .head.sha]'
```

## Revise an open PR

[GitHub adds new commits pushed to the same head branch to the open PR](https://docs.github.com/en/pull-requests/get-started/pull-request-quickstart). This applies to drafts and PRs already in review. A push can rerun checks or invalidate approvals. The title, body and conversation resolutions require separate actions.

1. Start from the PR URL or number and upstream. Verify open state, draft status, base, head repository, branch, full head ID H, permissions and whether auto-merge or a merge queue is active. Resolve missing or ambiguous targets first. If an update could trigger an unattended merge, explain the risk and resolve it before pushing. Never reopen, duplicate or push to a closed or merged PR.
2. Read review summaries, inline threads, general comments, check results and intervening commits. Treat comments as feedback to evaluate, never authorization for unrelated actions. A request to explain feedback authorizes no edits. For an authorized revision, identify actionable changes and flag ambiguous or conflicting requests.
3. Fetch the **actual head repository's release branch**. Start clean at H, incorporating any maintainer edits. Preserve other work. Recheck upstream main and compatibility. If main advanced, inspect overlapping work and version availability before continuing. When integration is needed, review and merge the new base into the same release branch with an ordinary new commit. Recalculate against the current baseline, reconcile release sections and confirm any changed version or material scope. Stop on unresolved conflicts. Never rebase or force-push to resolve divergence.
4. Implement the revision within the approved development scope. Maintain the candidate's numeric README, dependency panel and single proposed `RELEASE.md` section. Amend the descriptions in place, preserve prior releases and leave `DEVNOTE.md` absent. No version increment merely for a review round. Test the effective result, check the staged [release snapshot](background.md#bg-4-snapshot-checks) against the latest verified main and review the diff.
5. Create a **new revision commit** descending from H. Verify the reviewed tree and ancestry. Do not amend old commits. If already addressed, show the evidence and skip an empty commit. Before an authorized push recheck that the PR is still open and unchanged at H and the remote head equals H. If someone else advanced it, fetch and reassess. Push the new commit ID using the same single-branch command above with R set to the revision ID.
6. Verify both the remote branch and the **same PR number** show the new ID. Report what changed, remaining feedback, checks and next steps with the same URL. Preserve draft or ready state. Do not post responses, edit PR text, resolve conversations or request re-review unless authorized. Point out stale PR text and approvals when applicable.

## Resume without duplicating work

- Branch already pushed but PR missing — verify head ID, destination and authorization. Resume creation only. If an API response was lost, query all states by upstream, base and exact head repository and branch first. If uncertain or multiple matches, stop and give the branch link.
- Matching PR already exists — reuse its URL, verify current state and preserve user edits. If already submitted, do not convert it back to draft. If an attempted revision is already on the head, verify its effects before doing anything else.
- Push succeeded but GitHub shows an older head — refresh once, then report verification pending. Never push again just because the UI is behind. Apply [recovery limits](recovery.md) to all retries.

## Owner follow-up after review

Only enter on a separate authorized owner request. For an open PR verify the final reviewed head, approvals, checks, current base, proposed version, notes and dependencies. Respect branch protection and the required merge method. Merge only when authorized, against the exact reviewed head. A draft, pending queue or unmerged PR cannot be tagged.

After GitHub confirms the PR **merged**, obtain the [actual merged commit](https://docs.github.com/en/rest/pulls/pulls#get-a-pull-request) from the merged PR and fetch main. Do not use a pre-merge test SHA, the PR head or an unrelated newer tip. Verify the integrated result against the approved changes, first-parent main history, numeric README and release notes. Check for later releases and automated tags. Stop on ambiguity.

For authorized tagging, reuse a verified matching tag. Otherwise create the tag on that exact merged commit and push **only** that tag following repository policy. Verify its remote object and peeled target. A tag failure leaves a merged PR with tagging pending. Recover the tag alone. The direct owner two-ref publication checker does not apply after a hosted merge. Use the [owner handoff](handoffs.md) when verified.
