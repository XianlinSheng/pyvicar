# SOP-1. Revoke

1. Require an explicit revocation request. Resolve the intended branches and repository boundaries. Inspect effective guides on all active branches in scope, including nested and agent-specific guides. Exclude independent repositories, dependencies and global settings.
2. Record each branch's starting tip and guide contents or diffs in the [operation checkpoint](recovery.md). Work in clean, separate worktrees if switching would disturb work. Report inaccessible branches.
3. Remove the [declaration](initialize.md#repository-declaration) and equivalent ViCar enforcement text. Preserve unrelated edits, including text inserted inside a marked block. Remove an import only when introduced solely for this policy and no other instructions rely on it. Handle partial or duplicate markers by inspecting the actual text. Never erase a whole guide by pattern.
4. Keep README panels, dependencies, notes, plans, skill installation, versions, tags and history. Check the scoped diff and verify no applicable ViCar declaration or enforcement remains. Repeating an already completed removal is a no-op.
5. Commit or publish only when authorized, using the administrative exception in [SOP-0](initialize.md#baseline-cases). Report branches verified, local-only changes and unresolved guides separately. Do not claim full revocation after partial success.
