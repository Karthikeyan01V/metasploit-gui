# De-risking Spikes

A **spike** is a short, throwaway experiment that answers a question before we build on the answer. Spike code lives under `spikes/`, is never imported by the application, and is never shipped. The output of a spike is **knowledge**: a short findings note and an ADR in `docs/adr/`.

> **Safety rules for every spike**
> - Use a disposable virtual machine you own. Snapshot it first.
> - Everything stays on the machine itself or on loopback (`127.0.0.1`). **No exploitation, scanning or traffic to any other system is part of any spike.**
> - Use throwaway credentials. Never reuse a real password. Never commit findings that contain credentials or tokens.
> - Record only what is needed to answer the questions.

---

## S-001: Single-instance RPC and PTY feasibility

**Related:** ADR 0001, `ARCHITECTURE.md` section 4, NX-007
**Effort:** about 1 week part-time
**Needs:** a Kali VM (primary). Repeat the key checks on a Debian or Ubuntu VM with Rapid7's package, if time allows, so both install layouts are covered.

### Goal

Decide whether `msfconsole` under a PTY, with the `msgrpc` plugin loaded from a startup resource script, can serve both the console and the structured API safely, or whether the fallback (managed `msfrpcd`) is required.

### Setup notes

- Record `msfconsole -v` output, the install path, and whether it is the Kali or Rapid7 layout.
- Known from documentation: the `msgrpc` plugin is loaded with `load msgrpc`, and exposes the MessagePack API. When loaded from the console the default port is 55552, and `msfrpcd` uses 55553. The wire format is an HTTP POST of a MessagePack array `[method, args...]`, content type `binary/message-pack`, to the `/api/` endpoint.
- The plugin reports its accepted option names if loaded incorrectly. **Confirm and record the real option names** (they are expected to include host, port, user, password and SSL settings).

### Experiments

| # | Question | How to test | Evidence to record | Pass condition |
|---|---|---|---|---|
| 1 | Can `msgrpc` be loaded non-interactively from a resource script, with the credential taken from an environment variable, bound to `127.0.0.1` only? | Start `msfconsole` with a startup resource script whose Ruby block reads the credential from the environment and loads the plugin. If that fails, try the plain `load msgrpc ...` line in a 0600 resource file. | Exact script that worked, framework output, any error | Plugin loads, no secret on any command line |
| 2 | Is the secret absent from the process list? | While running: `ps -eo pid,args`, and read `/proc/<pid>/cmdline` as a *different* unprivileged user | Output (redact the secret if it appears, and note that it did) | Secret not visible to another user |
| 3 | Is the listener loopback-only and attributable to the child? | `ss -ltnp`. Then match the socket inode in `/proc/net/tcp` to a file descriptor under `/proc/<child pid>/fd` | Commands, output, a small Python proof-of-concept | Match works reliably and the bind address is `127.0.0.1` |
| 4 | TLS behaviour on loopback | Inspect the plugin's SSL option, try connecting with and without TLS | Behaviour and default | Documented decision: enable or not, and why |
| 5 | Do console and RPC share state? | In the console, create a harmless loopback-only listener **job**, for example a handler bound to `127.0.0.1` (use the framework's own defaults, and record them). Compare console `jobs` with RPC `job.list`. Repeat for `sessions` and `session.list` if a loopback test session on your own VM is created. | Both outputs side by side | Same objects visible from both |
| 6 | Where does output of an RPC-started module go? | Start a module with no network side effects through `module.execute`. Watch the PTY and the framework log. If no suitable module exists, record "not tested". | Observation and where output appeared | Documented. Confirms the hidden-console plan |
| 7 | Failure modes | While RPC is connected: type `unload msgrpc`, then `exit`, then send `SIGTERM`, then `SIGKILL` to the child | What the client observed each time, how quickly, and whether the PTY signalled it | Every case detectable by a supervisor within a few seconds |
| 8 | Cold start and memory | Time from spawn to first successful `core.version`. Resident memory afterwards. | Numbers on the VM, with its CPU and RAM | Recorded. Informs the UI "starting" state |
| 9 | Do RPC shapes match our plan? | Call `auth.login`, `core.version`, `module.search`, `module.info`, `module.options`, `module.compatible_payloads`, `job.list`, `session.list` for about 10 modules across categories. Save raw replies as JSON fixtures. | Fixture files, with the framework version in the filename | Option `type` values and fields documented. Unknown fields noted |
| 10 | Is there a framework-provided module metadata cache for fast listing? | Look under the install directory and `~/.msf4` for module metadata files. Compare with `module.search`. | Paths, formats, whether they are stable | Decision on whether the cache is used or ignored |
| 11 | Can the Rapid7 container image run in CI? | Check Rapid7's documentation for the current official image. Try a pipeline job that starts it and calls `core.version`. | Image name, startup time, resource use | Integration tests can run in GitHub Actions |

### Decision rules

- Adopt **AttachedBackend** as the default if experiments 1, 2, 3, 5 and 7 pass.
- If experiment 1 fails only because of the environment variable, but works with a 0600 resource file in `$XDG_RUNTIME_DIR`, adopt it with that mechanism and document the weaker guarantee.
- If experiment 5 fails (state is not shared) or 7 shows undetectable failures, make **ManagedDaemonBackend** the default and revise the console design.
- Record everything that surprised you. Surprises are the point of a spike.

### Deliverables

1. `docs/adr/0001-...` updated from *Proposed* to *Accepted* (or superseded), with the evidence.
2. Fixtures under `tests/fixtures/rpc/<framework-version>/`, containing no credentials or tokens.
3. A short findings note appended to this file.
4. Updated `ARCHITECTURE.md` if anything changed.

### Findings template

```text
Date:
Framework version and install type:
Distribution and version:
Experiment #:
  What I did:
  What I observed:
  Pass / fail / not tested:
  Surprises:
Decision:
```

---

## S-002: Terminal widget evaluation

**Related:** ARCHITECTURE section 4, NX-008
**Effort:** about 1 week part-time

### Goal

Choose how the integrated console is drawn.

### Candidates

1. A pure-Python terminal emulator library (such as `pyte`) with a custom Qt widget that paints the screen grid.
2. The `xterm.js` terminal inside QtWebEngine.

### Test cases (same for both)

| Case | Expectation |
|---|---|
| `msfconsole` banner and colours | Renders correctly |
| Tab completion for module paths | Works |
| Long output and paging | Smooth, scrollback capped |
| Window resize | New size reaches the framework and output re-wraps |
| Copy and paste, including multi-line paste | Works without surprises |
| Unicode and wide characters | Correct cell widths |
| Escape-sequence handling | Clipboard (OSC 52), arbitrary title setting and hyperlink sequences are **ignored** |
| Idle CPU and memory | Low |
| Starting a second terminal | No interference |

### Evaluation criteria

Correctness on the test cases, security surface (a browser engine and a JavaScript supply chain versus a small Python dependency), packaging impact on Debian, Ubuntu and Kali, estimated effort to reach quality, maintainability for a solo maintainer.

### Deliverable

ADR with the decision, a screenshot-level description of results, and the `TerminalView` interface the application will code against.

---

## S-003: Debian packaging dry run

**Related:** ADR 0003, NX-009
**Effort:** about 1 week part-time

### Goal

Prove that a minimal, correct `.deb` that depends on distro PySide6 installs and runs on every target, and learn the packaging pitfalls early.

### Steps

1. Create a trivial Python package that opens an empty Qt window and prints its version.
2. Package it as `msf-nexus` (`Architecture: all`) using `debhelper-compat`, `dh-python` and `pybuild`.
3. Build in a clean container. Run `lintian`.
4. For each target (Debian 13, Ubuntu 24.04 LTS, Ubuntu 26.04 LTS, Kali rolling): confirm each dependency package exists and note its version, install the `.deb` with `apt install ./file.deb`, and run `QT_QPA_PLATFORM=offscreen msf-nexus --version`.
5. Test upgrade, removal and purge. Confirm no files remain outside user data.
6. Confirm that installing does not pull in, replace or conflict with `metasploit-framework`.

### Dependencies to verify on every target

`python3-pyside6.qtcore`, `python3-pyside6.qtgui`, `python3-pyside6.qtwidgets`, `python3-msgpack`, and the terminal-emulator library if chosen. Debian 13 ships PySide6 6.8.2.1 and Ubuntu 26.04 ships 6.10.x (both verified). Ubuntu 24.04 and Kali rolling are **not yet verified**.

### Deliverable

ADR 0003 updated with the per-distribution matrix, the final `Depends` line, and the decision on whether a self-contained fallback is needed.
