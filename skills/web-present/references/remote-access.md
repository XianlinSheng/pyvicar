# Deliver to a remote browser

Identify the machine and network namespace running the viewer. Use the user's existing SSH destination or alias. Ask for a missing route when needed. Never infer a reachable SSH address from a compute hostname alone. Use only permitted hosts. A visualization host with shared storage can serve completed results when compute nodes are inaccessible.

```sh
python3 "$P" show "$S" report.html --ssh alice@cluster --local-port 8765 --json
python3 "$P" status "$S" --link --ssh alice@cluster --local-port 8765 --json
# To reopen the saved revision after shutdown or a failed launch
python3 "$P" open "$S" --ssh alice@cluster --json
```

Return the printed `tunnel` and `url`. Tell the user to run the tunnel on their own machine, keep it open and then open the private URL there. A typical command is

```sh
ssh -NT -o ExitOnForwardFailure=yes -L 127.0.0.1:8765:127.0.0.1:41327 alice@cluster
```

The remote port is chosen dynamically. If the local port is busy, change only the local port in both the command and link. Stop the tunnel with Ctrl+C when done. A user-run SSH client can outlive the viewer.

- For a compute node reached through a login host, supply `--jump alice@login --ssh alice@node042`. SSH must terminate on the host serving the private socket. Use an SSH config alias for unusual connection settings.
- On a shared host prefer `--unix --ssh alice@cluster` if the site supports SSH forwarding to Unix sockets. The launcher supplies an owner-only socket path in the command. For TCP the server binds only to 127.0.0.1. Use that numeric loopback address in the browser. Keep the URL fragment private even over a tunnel.
- After launch, run `status` on the same host. If shell cleanup ends detached processes, use `open "$S" --foreground --ssh alice@cluster` in an allowed persistent terminal. Run publishers separately. If forwarding is disallowed, deliver offline files. Never open a public listener as a workaround.
- A session and its files are private to the agent's Unix account. Use a fresh directory, trusted HTML and trusted local inputs. Do not use this temporary viewer as a public or multi-tenant hosting service.
