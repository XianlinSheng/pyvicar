# User instructions for every SOP

Assume the user is new to GitHub. At a decision, interruption or completion, explain in plain language what happened, what the next action accomplishes, who does it and how. Give the exact button, link, command or example reply needed. Keep routine Git details short. Do the work the agent can perform within the request.

Use real clickable Markdown links in the response. Take the PR URL from GitHub. For a commit use the verified upstream web URL plus `/commit/<full-commit-id>`. For a branch use the verified head repository's web link. Never invent a link or expose credentials. For local-only results name the path or local branch instead. Adapt these examples to verified state.

## Owner merge or completed owner follow-up

> Done. Version 1.3.0 is on main and tagged `v1.3.0`. Tests passed and the local temporary branch was removed. Open **View the merged changes** to check the result. No further action is needed.

Make the bold text a link. Omit cleanup claims that do not apply. If a step remains, separate published results from pending cleanup, include the result link and explain the precise next action. A Git tag alone does not imply a GitHub Release page exists.

## Contributor draft

> I created **draft pull request #42**. Main is unchanged. Open the link and check **Files changed**. When you're happy, return to **Conversation** and click **Ready for review** in the merge box. If the owner isn't already assigned and you can select reviewers, choose them under **Reviewers**. Wait for the owner to review, merge and tag the release. If they request changes, come back with this link and say “Address the review comments and update this PR.”

Link the PR number. If the author cannot request reviewers, tell them to share the link with the owner through their usual channel. Do not send it for them. See [GitHub's review instructions](https://docs.github.com/en/pull-requests/how-tos/create-pull-requests/changing-the-stage-of-a-pull-request).

## Revision

> I pushed the requested fixes to **PR #42**. Open **Files changed** to check them. The same PR is still in review. Wait for the checks and the owner's feedback. You don't need to open another PR.

Link the same PR. If still a draft, repeat the **Ready for review** step. If a review was dismissed, explain how to request another review or contact the owner. If checks failed or comments remain, name the unresolved issue and offer a specific next step.

## Other handoffs

- **Initialize, revoke, branch creation or ordinary development** — name the affected branches and what remains local. For uncommitted work give a next request such as “Review and commit these changes.” For completed setup say when no additional action is required.
- **Missing GitHub authentication** — if using GitHub CLI, tell the user where to run `gh auth login`, select their host and browser login, then return and say “Retry the access check.” Never request a pasted token. If the CLI is unavailable, use a supported connection or give the [CLI install link](https://cli.github.com/).
- **Direct merge blocked** — explain the exact restriction and offer “Create a draft PR instead.” If a fork is needed, link the upstream repository and explain **Fork → Create fork**, then ask for the fork link. Respect project access policies.
- **Incomplete draft** — link the verified branch if pushed. State that no PR was verified, identify the blocker and give a resume instruction. Do not tell the user to submit a nonexistent PR.
