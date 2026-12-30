# ViCar conventions

## BG-1. Compatibility and version selection

Use the latest authoritative main release as the baseline. Compare public interfaces, defaults, return values, file formats, configuration, side effects and documented usage. Determine what shipped from the tagged snapshot and relevant history. Check actual implementation, tests and docs when notes are incomplete. A branch point or a missing entry alone cannot establish that functionality is new.

Follow [SemVer](https://semver.org/) for numeric increments. Use three nonnegative decimal integers without leading zeroes. Apply the same selection convention during 0.x development. No separate prerelease phase.

| Highest effective change since 1.2.3 | Next version |
|---|---|
| Incompatible behavior, removal, rename, newly required argument | 2.0.0 |
| Compatible functionality addition, optional argument or deprecation | 1.3.0 |
| Compatible correction restoring intended behavior | 1.2.4 |

Reset all lower components. A fix that breaks a supported contract needs major development. Internal work without user impact does not force a bump. If no releasable change remains, stop release preparation and explain. Do not mint a version just to record administration.

`dev-major-renderer` permits incompatible work. `dev-renderer` requires compatibility. Neither reserves a version. Changes to a feature introduced only in this development cycle can be folded into its final description. Recheck if another branch ships it first.

Prefer compatible additions. Track deferred incompatible work in the project's separate feature change plan (default `CHANGEPLAN.md` if none is designated). Describe the affected usage, proposed revision and migration. Preserve unrelated items. Planned work never counts toward the release or moves automatically into notes. Do not create a plan for a read-only request.

## BG-2. Root README panel and managed dependencies

Keep one project panel in the root README. Preserve the surrounding content and established project name. Strip just the initial `dev-` from a new development branch name. For example `dev-major-renderer` gives `vicar3d-major-renderer`. A release panel looks like this.

```html
<pre>
vicar3d-1.3.0
External: utils-1.2.3
External: pyvicar-2.1.0
</pre>
```

Use one `External:` line per managed external repository. Omit these lines if there are none. No `v` prefix on the project version in the README. The Git tag is `v1.3.0`.

Identify the managed external repositories from project guidance, existing panel, submodules, manifests and locks. Check additions, removals and changed pins, including a new revision with unchanged display version. Use the **effective staged or committed revision**, never simply the dependency's current checkout. For a ViCar dependency read its README at that revision. Otherwise use its own authoritative version system. Preserve exact pins in the project's normal mechanism.

Managed repositories need a formal version system. Identifiable development revisions are allowed during development. For release verify **all** dependencies are released and that their versions and actual pins agree. An unavailable revision, dirty unrecorded dependency, unknown version or development-only pin blocks release. Do not guess, substitute a tag or silently upgrade.

## BG-3. Notes

Track a root `DEVNOTE.md` on development branches. Start empty on a new branch. For existing development, [reconstruct the outstanding entries](initialize.md#reconstruct-development-notes) during initialization. Omit headers, dates, metadata and commit chronology. Explain what changed, how to use it, and migration when needed.

```markdown
- **Added** `Scene.export(path)` saves the scene as OBJ or GLB according to the file extension.
- **Changed** `Camera.look_at(target)` now accepts a position. Pass `obj.position` instead of `obj`.
- **Fixed** `Scene.load(path)` failing on non-ASCII paths.
```

- New functionality gets one **Added** entry. Amend it in place for later improvements, fixes or renames. Remove it if abandoned.
- For existing functionality use **Changed**, **Deprecated**, **Removed** or **Fixed**. Verify prior availability against the released baseline. Consolidate repeated edits. Drop reverted changes.
- Tests, formatting and internal improvements can leave accurate entries unchanged. Every development commit still requires review.
- Track `RELEASE.md` at the root. Keep its title and historical sections. Insert one new `## 1.3.0` section before older versions with the final entries. Document even a fix to the immediately preceding release. Remove `DEVNOTE.md` from the release tree. Preserve the independent feature change plan.

## BG-4. Snapshot checks

Run [check_snapshot.py](../scripts/check_snapshot.py) with Python 3 from the target repository root. Replace `$SKILL` with the absolute path to this skill. It reads the **index** by default. Add `--at HEAD` or a recorded commit ID to verify committed content. Use `--readme README.rst` for a different root name.

```sh
python3 "$SKILL/scripts/check_snapshot.py" dev vicar3d dev-renderer
python3 "$SKILL/scripts/check_snapshot.py" release vicar3d 1.2.3 --at "$M" --baseline
python3 "$SKILL/scripts/check_snapshot.py" release vicar3d 1.3.0 --base "$M" --bump minor
python3 "$SKILL/scripts/check_snapshot.py" release vicar3d 1.3.0 --at "$R" --tag
```

Use `--baseline` to screen the old main against the previous local tag. Inspect **every** flagged administrative diff, including any repository-specific guide paths the checker does not recognize. Use `--tag` to require an exact tag target for a new release. Independently compare local tag IDs with the authoritative remote.

These read-only checks cover structure, version arithmetic with a base, retained release sections and optional local tag target. They cannot determine public compatibility, correct usage descriptions, dependency provenance or authorization. Review those separately. If tooling is unavailable, perform equivalent checks against Git blobs and refs. Resolve discrepancies before proceeding.
