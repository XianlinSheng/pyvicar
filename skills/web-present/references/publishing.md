# Publishing from an agent

Set `P` to the absolute path of this skill's `scripts/present.py`. Use a dedicated owner-only session directory. The command creates it if needed. No server configuration or Python package is required.

```sh
S="$PWD/demo-session"
printf '%s\n' 'Preparing results…' | python3 "$P" show "$S" - --as text --title 'Run review'
python3 "$P" put "$S" main report.html --assets figures
python3 "$P" put "$S" table data.csv --title 'All samples'
python3 "$P" put "$S" movie result.mp4
python3 "$P" put "$S" files bundle.zip --as download
printf '%s\n' 'Finished step 200' | python3 "$P" append "$S" progress -
python3 "$P" status "$S" --json
python3 "$P" stop "$S"
python3 "$P" open "$S" --json
```

The session stores copies of finished files. Wait for producers to close or atomically replace their outputs. In parallel work publish once from the coordinator. An invalid update leaves the last published layout intact. Only `show` and `open` start a viewer. Further `put`, `append` and `publish` operations still work after it exits.

## Content

- IDs contain letters, digits, underscores or hyphens. Multiple files in `show` receive `main`, `item2`, `item3` and so on. Use `--as text|log|csv|json|html|image|audio|video|download` to specify the type. Use a file for binary data. Unknown files download as attachments. Markdown and source preview as text. Use a browser-playable codec for media.
- Supply an HTML entry file with repeated `--assets PATH` for explicit adjacent files or directories. Each is placed under its basename, preserving descendants. Avoid links, hidden files and unrelated content. The viewer isolates HTML in a sandbox. Inline CSS and native HTML controls work. For a reviewed file only, `--scripts` allows JavaScript inside that sandbox. Use local assets, no remote dependencies. Keep links to downloadable files in dedicated items. Replacing an HTML item resets its internal state.
- Text previews show up to 128 KiB. CSV shows the first 200 rows and 50 columns. Download for full data. Append retains the latest 1 MiB of a UTF-8 log. Keep full logs separately. For a continuous pipe use `producer | python3 "$P" append "$S" log - --follow`. Sanitize the stream first. Without `--follow`, stdin publishes at EOF.
- The limit is 100 items and 4 GiB of snapshot data per workspace including recent replacements. Superseded copies become eligible for removal on a later publication after 180 seconds. Stop the viewer before archiving or removing a workspace. Keep the original products separately.

## One transaction

Use this to replace the layout, order or remove items, or publish mutually dependent results together. Paths resolve relative to the JSON file or the current directory for stdin. Only accept trusted manifests since they name local files. No shell commands are evaluated.

```sh
python3 "$P" publish "$S" - --json <<'JSON'
{
  "title": "Solver comparison",
  "state": "preliminary",
  "items": [
    {"id": "result", "type": "text", "text": "Two runs completed. The third is pending."},
    {"id": "view", "file": "comparison.html", "assets": ["plots"]},
    {"id": "data", "file": "samples.csv", "title": "Probe readings"}
  ]
}
JSON
```

Use `--expected-revision N` to reject stale edits. Use a unique `--request-id` when retrying the same operation to avoid duplicate appends. The last 128 request IDs are remembered. Concurrent changes are serialized. The browser fetches the latest complete layout and may skip intermediate revisions.

## Lifetime

Startup options apply to a new viewer only. `--wait 600` allows ten minutes before the first visit. Each tab renews its own lease while connected. Normal close uses a best-effort notification and `--grace 20` seconds after the last tab. Lost connections and suspended tabs can take `--lease 120` seconds plus grace to expire. Reload and short reconnects normally keep the same URL. If the viewer has exited, use `open` and provide the new link. The stop button or `stop` closes the whole viewer. Solvers, publishers, SSH clients and files are independent.
