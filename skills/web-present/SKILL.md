---
name: web-present
description: Show results in a live private browser viewer from a Linux shell or headless cluster. Use for arranged test output, reports, arbitrary HTML, logs, plots, tables, movies and comparisons that update while the user watches. Includes local and SSH access.
---

# Web Present

Maintained in [XianlinSheng/pyvicar](https://github.com/XianlinSheng/pyvicar) under `skills/web-present/`. This skill works independently with Linux and the Python 3.8+ standard library. Keep the scripts and assets together.

Start with the question the user wants answered. Select the useful evidence. Check the output and redact credentials, host details, private paths and unrelated results. For a custom arrangement see [presentation design](references/presentation-design.md). For a quick look, pass ordinary files directly.

## Publish

Resolve `P` to the absolute path of `scripts/present.py` beside this SKILL.md. Choose a new private directory per presentation, separate from inputs and any asset folder. Reuse its absolute path across turns. In this checkout use ignored `working/` for sessions.

```sh
session="$PWD/review-session"
python3 "$P" show "$session" summary.html --title 'Regression review' --json
python3 "$P" put "$session" timings elapsed.png
python3 "$P" put "$session" results results.csv --state complete
python3 "$P" status "$session" --json
```

- `show` opens a viewer and replaces the whole layout, reusing its URL while running. It accepts multiple files, or `-` for stdin. To keep the existing layout, use `put SESSION ID FILE` with the same ID for subsequent updates. The first item from `show` is `main`. Republish after generating new files. Source edits alone do not trigger refresh.
- See [publishing](references/publishing.md) for streaming, atomic multi-item updates, reviewed JavaScript, size limits, status, shutdown and reopening. Browser viewers are read-only for content. Use local commands to publish.
- For **SSH, WSL, clusters, containers or remote agent shells**, check [remote access](references/remote-access.md) before launching. Supply the correct SSH destination if needed. Keep the listener private. Respect host policies.

## Hand off and verify

1. Confirm `running` with `status` after launch. If `show` saved the files but could not open a socket, retry with `open SESSION` once the problem is resolved. This preserves the revision. If the environment reaps background processes, use a persistent foreground terminal.
2. Give the user the returned **private link including its fragment** in the private conversation. For a tunnel include the exact command to run on the browser machine first. Never publish the link to a shared log or paste it into a report. Use `status SESSION --link` to recover it. Include what to inspect and whether the results are preliminary.
3. Keep the same session for follow-ups. `revision` is the saved layout, `served_revision` is loaded by the viewer, and `acknowledged` lists revisions applied by active tabs. Distinguish these from a person reading the results. Let the user view at their own pace. Closing the last tab automatically stops the viewer after a grace period. The saved workspace can be reopened with `open SESSION`.
4. If serving is unavailable, deliver the curated files or a self-contained offline HTML page, state the limitation and preserve the inputs.
