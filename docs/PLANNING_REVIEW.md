# MSF Nexus — Planning and Architecture Review

**Status:** Draft for maintainer approval · **Date:** 2026-12-20 · **Scope:** planning only, no application code

This document answers the 18 deliverables requested in the project brief. Where a deliverable is large, it lives in its own file and is linked below.

| # | Deliverable | Where |
|---|---|---|
| 1 | Honest feasibility opinion | [§1](#1-feasibility-opinion) |
| 2 | Missing requirements | [§2](#2-missing-requirements-and-corrections-to-the-brief) |
| 3–4 | Recommended stack and reasoning | [§3](#3-technology-stack-decision) |
| 5–6 | System architecture and all 10 Mermaid diagrams | [ARCHITECTURE.md](../ARCHITECTURE.md) §2–§3 |
| 7 | RPC versus PTY decision | [ARCHITECTURE.md](../ARCHITECTURE.md) §4 |
| 8 | Dynamic configuration engine | [ARCHITECTURE.md](../ARCHITECTURE.md) §5 |
| 9 | Security architecture and threat model | [SECURITY.md](../SECURITY.md), [THREAT_MODEL.md](THREAT_MODEL.md) |
| 10 | First-launch automation | [ARCHITECTURE.md](../ARCHITECTURE.md) §6 |
| 11 | Debian packaging architecture | [ARCHITECTURE.md](../ARCHITECTURE.md) §7 |
| 12 | Repository structure | [ARCHITECTURE.md](../ARCHITECTURE.md) §8 |
| 13 | Development roadmap | [ROADMAP.md](../ROADMAP.md) |
| 14 | Technical challenges and risks | [§4](#4-technical-challenges-and-risks) |
| 15 | MVP v0.1 acceptance criteria | [§5](#5-mvp-v01-acceptance-criteria) |
| 16 | License recommendation | [§6](#6-license-recommendation) |
| 17 | GitHub Issues and Milestones | [INITIAL_ISSUES.md](INITIAL_ISSUES.md) |
| 18 | Detailed first development task | [§7](#7-first-development-task-task-001) |

Facts that were checked against current sources while writing this review are marked **(verified)**. Statements about Metasploit behaviour that must be proven on a real installation are marked **(validate in spike)**. Nothing in this repository should claim a feature works until it has been tested.

---

## 1. Feasibility opinion

**Verdict: feasible, if the scope is staged and three early assumptions are corrected.**

Putting a native GUI around the existing Metasploit Framework is a proven pattern. Armitage is the best-known precedent of a GUI that drives Metasploit through its RPC interface. Metasploit publishes two RPC interfaces: a MessagePack API (the `msgrpc` plugin or `msfrpcd`, default port 55553) and a separate JSON-RPC web service (bearer-token auth, default port 8081) **(verified)**. You do not need to rewrite or fork anything.

The difficulty is not "can it be built". It is that the brief describes **three products in one**:

1. A terminal wrapper plus metadata browser. This is the core, it is achievable, and it is where the real value is.
2. A form-generation engine. Achievable, but with many edge cases.
3. A pentest case-management and reporting platform (assessments, scope, evidence, findings, HTML/PDF reports). Mature open-source projects exist here (Dradis CE, Faraday, PwnDoc, Ghostwriter). This is a separate product with its own long tail.

My recommendation is to build 1 and 2 to a high standard, ship a deliberately small version of 3, and treat the rest as v1.x.

### Component feasibility

| Component | Feasibility | Effort | Honest note |
|---|---|---|---|
| Dashboard | High | Small | Mostly framework detection and status calls. |
| Console (PTY) | High | Medium | Spawning a PTY is easy. **PySide6 has no terminal widget**, so one must be built or embedded (see ARCHITECTURE §4). |
| Module Explorer | High | Medium | Thousands of modules, so it needs lazy loading and a proper Qt model/view. |
| Dynamic configuration | Medium-high | Large | The core idea is sound. Option dependencies (payload, target, action) and `RHOSTS` syntax are the hard parts. |
| Payload Browser | High | Small-medium | Same machinery as the Module Explorer. |
| Sessions | Medium | Medium | Listing is easy. Safe interactive I/O with sessions is much harder. |
| Jobs | High | Small | Straightforward RPC. |
| Workspaces / assessments | High | Medium | Technically easy, scope-creep risk is high. |
| Reports | Medium | Medium-large | Markdown/HTML are easy. PDF via Qt's `QPdfWriter` is feasible. |
| Security Center | Medium | Medium | Some checks (AppArmor state, dependency health) vary by distro. |
| `.deb` for Kali/Debian/Ubuntu | Medium | Medium-large | One distro is easy. Three distros with different PySide6 versions is a real test matrix. |

### Where the brief needs correcting

These are the places where I disagree with, or must refine, the brief. They affect architecture, so they are listed first.

**1. Running `msfconsole` under a PTY plus a separate `msfrpcd` creates two Metasploit instances.**
Sessions and jobs live in the memory of the framework process that created them. A console in one process and an RPC daemon in another would not see each other's sessions or jobs. Only database content is shared. The design therefore uses **one framework instance**: `msfconsole` runs under the PTY and loads the `msgrpc` plugin so the RPC server lives inside the same process **(validate in spike S-001)**. Details are in ARCHITECTURE §4.

**2. Metasploit RPC does not support Unix domain sockets.**
Both RPC interfaces are TCP/HTTP(S) **(verified)**. The brief's "Unix domain socket permissions" cannot be applied to the framework RPC. The compensating controls are loopback-only binding, a random port, a per-launch random credential, listener-ownership verification, and never putting secrets on a command line. Unix sockets remain relevant only for a future privileged helper.

**3. `msfrpcd` takes its password on the command line (`-P`) (verified).**
Command lines are readable by every local user through `/proc/<pid>/cmdline`. The design avoids this by passing credentials through the child's environment into a startup resource script. Never use `-P` or `Pass=` on a visible command line.

**4. The GUI's safety checks cannot cover Console Mode.**
The integrated console is the real `msfconsole`. Anything typed there bypasses scope checks, confirmations and audit rules that exist in GUI Mode. This cannot be engineered away without crippling the console. It must be stated plainly in the UI and in the documentation. The guardrails are protection against *mistakes by honest operators*, not a security boundary against a malicious one.

**5. RPC `module.execute` returns a job id, not module output (verified by the behaviour of existing client libraries).**
Client libraries get module output by running the module through an RPC *console* object. When execution lands (v0.6), output will come from a dedicated hidden RPC console per run. This is a known design problem, not a blocker.

**6. Debian and Ubuntu archives do not ship Metasploit.**
Kali packages `metasploit-framework` (6.5.x at the time of writing, installing under `/usr/share/metasploit-framework`) **(verified)**. Rapid7's own packages install under `/opt/metasploit-framework` and register `/usr/bin` links via `update-alternatives` **(verified)**. Both use the package name `metasploit-framework`. A hard `Depends: metasploit-framework` would make the `.deb` uninstallable on stock Debian/Ubuntu. Use `Recommends`.

**7. The package will be `Architecture: all`, not `amd64`.**
A pure-Python application has no architecture-specific files. The artifact is `msf-nexus_1.0.0-1_all.deb`. It becomes `amd64`/`arm64` only if a compiled helper is added (not planned).

**8. Your milestone order and your release order disagree.**
Milestones put the console at M6 (after the configuration engine), but the release plan puts the console in v0.3 (before it). I recommend the console moves forward and is delivered together with the Module Explorer. Proposed milestone names are in INITIAL_ISSUES.md.

**9. Security as a "layer" is better modelled as a mandatory gate plus cross-cutting services.**
Your Layer 4 sits below the integration layer in the diagram. In practice the **policy gate** must sit *in the call path* between services and integration so that no active action can skip it. Secrets, audit logging and sanitizers are cross-cutting libraries used by several layers. See ARCHITECTURE §2.

**10. AppArmor will not confine what matters most.**
A profile can confine the GUI process well. It cannot sensibly confine `msfconsole`, which legitimately needs broad network and file access. If the GUI's profile launched it confined, Metasploit would break. The realistic design is a profile for the GUI process and an unconfined (or separately authored, complain-mode) child. Also, AppArmor availability differs by distro (verify per target in M8).

### Things I will not promise

- Full Metasploit feature parity. The GUI exposes what the RPC API and the console provide, and nothing more is claimed until tested.
- Support for all Debian-based distributions. Supported targets are those that pass the automated install-and-launch test matrix.
- Complete console compatibility before it has been tested against interactive flows (meterpreter, `sessions -i`, tab completion, paging).
- That the GUI can verify that you are *authorized* to test a target. It can only enforce the scope you declare.

---

## 2. Missing requirements and corrections to the brief

**Framework and process management**
- What happens when the user already has `msfconsole` or `msfrpcd` running? (Attach, refuse, or run a separate instance.)
- Crash recovery, orphaned child processes, and clean shutdown with timeouts.
- A supported-versions policy for Metasploit (for example "latest Kali plus latest Rapid7 build"), and tolerance of RPC differences between versions.
- Startup time (the framework loads thousands of modules and can take many seconds) and memory footprint. The UI needs a proper "starting" state.
- Behaviour when the user types `unload msgrpc` or `exit` in the console.

**Data**
- A defined relationship between a Nexus *assessment* and a Metasploit *workspace* (recommendation: one-to-one, with Nexus storing scope and notes, and reading hosts, services and loot through RPC rather than duplicating them).
- Data retention, evidence deletion, and export/backup.
- Local storage permissions (0700 directories, 0600 files) and a recommendation for full-disk encryption.
- Handling of untrusted content: banners, hostnames, filenames and session output come from targets and must be treated as hostile input.

**Security and governance**
- A policy for the project itself: what features will never be added (stealth, persistence, evasion), acceptable-use statement, and how abuse reports are handled.
- Refusing to run as root by default.
- An audit log design (tamper-evident, redacted).
- Secret redaction in logs, previews and reports.
- A no-telemetry policy stated explicitly, and an opt-in-only update check.

**Product**
- Accessibility, HiDPI, dark/light themes and keyboard navigation.
- X11 and Wayland behaviour (Kali defaults differ from Ubuntu GNOME).
- Export of a configuration as a Metasploit resource script (`.rc`), which makes "configuration preview" genuinely useful.
- Internationalisation hooks (even if only English ships in v1.0).
- Performance requirements: module list must stay responsive with 5,000+ entries.

**Engineering**
- A fake RPC server and recorded response fixtures, so most tests run without Metasploit.
- Integration tests against a real framework (Rapid7 publishes a container image; **validate in spike S-001** that it fits CI).
- Dependency policy: prefer Debian-packaged libraries, and keep the dependency list small.
- An architecture rule enforced by tooling (import-linter or equivalent) so AI-generated code cannot quietly break layering.
- Architecture Decision Records (ADRs) for every significant choice.
- DCO sign-off or a CLA for contributions, and a Code of Conduct.

**Legal and branding**
- "Metasploit" is a Rapid7 trademark. Your repository is named `metasploit-gui` and the product is "MSF Nexus". Use the name descriptively, add a non-affiliation notice everywhere, and consider checking Rapid7's brand guidance before v1.0. This is not legal advice.

---

## 3. Technology stack decision

### Options compared

| Criterion | Python + PySide6 | Rust + Qt | C++ + Qt | Python-only (no Qt) | Python + Rust hybrid |
|---|---|---|---|---|---|
| Speed of AI-assisted development | **Best** | Slow | Slow | Fast | Medium |
| Maintainability for a non-expert maintainer | **Best** | Hard | Hard | Good | Medium |
| UI performance for this workload | Sufficient | Excellent | Excellent | Limited toolkits | Sufficient |
| Memory safety | Safe (interpreted) | **Best** | Weakest | Safe | Best where Rust is used |
| Debian packaging | **Easy** (distro PySide6 exists) | Hard (Qt bindings immature) | Medium | Easy | Medium (arch-specific) |
| Terminal-widget options | pyte or embedded web terminal | Very limited | QTermWidget | Very limited | Same as Python |
| Licensing | LGPL, manageable | Varies by binding | LGPL/GPL | Varies | Mixed |

### Recommendation

**Python 3.11+ with PySide6, no Rust in v1.0.**

- **Performance is not the bottleneck.** The slow parts are the Ruby framework and the network. The UI is I/O-bound. Large lists use Qt's model/view, not one widget per row.
- **Security.** Rust's memory safety is valuable, but the dominant risks for this app are logic-level (injection, path handling, secret handling, rendering hostile text). Those are addressed by design and testing, in any language.
- **Packaging.** PySide6 is packaged in Debian 13 (6.8.2.1, split into `python3-pyside6.qt*` packages) **(verified)** and in Ubuntu 26.04 LTS (6.10.x, in `universe`) **(verified)**. Availability on Kali rolling and Ubuntu 24.04 LTS must be verified in spike S-003.
- **Rust later, for one reason only:** a privileged helper, if the project ever needs one. It would be a separate small binary with a fixed, narrow interface.
- **JavaScript:** not needed. The only credible use is `xterm.js` inside QtWebEngine as the terminal widget. That is evaluated in spike S-002 and is not the default because it pulls a browser engine into a security tool.

### Final stack

| Component | Choice | Reason | Revisit when |
|---|---|---|---|
| GUI | PySide6 (Qt for Python, **not PyQt6**) | LGPL licensing, packaged by Debian and Ubuntu | A required Qt module is missing in a target distro |
| Language | Python 3.11+ | `tomllib`, typing, AI-assistant familiarity | — |
| Framework link | Metasploit MessagePack RPC via the `msgrpc` plugin, own thin client | Public API, loopback, no extra daemon | JSON-RPC proves simpler in S-001 |
| Console | PTY (`pty`/`os.openpty`) + terminal widget behind a `TerminalView` interface | Native `msfconsole` behaviour | S-002 favours embedded xterm.js |
| Terminal emulation | `pyte` (default candidate) | Pure Python, no browser engine | S-002 |
| RPC encoding | `msgpack` | Debian-packaged | — |
| Local data | SQLite (standard library) | Local-first, no server | — |
| UI preferences | `QSettings` | Native, no extra code | — |
| Paths | `platformdirs` or hand-written XDG logic | Tiny, well known | — |
| Framework DB | Existing PostgreSQL, accessed **only through Metasploit** | Never talk to the DB directly | A data-service API is adopted later |
| Packaging | Debian-native (`debhelper`, `dh-python`, `pybuild`) | Policy-compliant, uses distro libraries | A multi-distro self-contained build becomes necessary |
| Tests | pytest, pytest-qt (`QT_QPA_PLATFORM=offscreen`), hypothesis for fuzzing | — | — |
| Static analysis | Ruff (including the `S` security rules), mypy, CodeQL | — | — |
| Supply chain | pip-audit, Dependabot, SBOM generation | — | — |
| CI | GitHub Actions with Debian/Ubuntu/Kali containers | Tests what is actually packaged | — |

Dependency licences to record in `THIRD_PARTY_NOTICES` when adopted: `pyte` is LGPL-licensed and `msgpack` is Apache-2.0 (confirm at adoption time).

---

## 4. Technical challenges and risks

| ID | Risk | Likelihood | Impact | Mitigation | When |
|---|---|---|---|---|---|
| R1 | Single-instance RPC+PTY design does not behave as expected | Medium | High | Spike S-001 before any UI work. Fallback: managed `msfrpcd` plus RPC console objects behind the same `FrameworkBackend` interface. | M1 |
| R2 | Terminal widget quality (resize, alt-screen, wide characters, selection, paste) | High | Medium | `TerminalView` abstraction. Spike S-002. Budget 2–3 weeks. | M4 |
| R3 | Option dependencies break generated forms (payload, target and action change the option set) | High | Medium | Treat options as a function of (module, target, action, payload). Re-query on change. Degrade unknown option types to a safe text field, never hide required options. | M5 |
| R4 | `RHOSTS` syntax is rich (CIDR, ranges, `file:`, `cidr:`, `rand:`) | High | Medium | Validate syntactically in the client. Leave authoritative parsing to the framework. Scope checks apply only to forms the engine can resolve, otherwise block with an explanation. | M5, M7 |
| R5 | Scope creep from reports/findings | High | High | Tiered v1.0 scope (ROADMAP). Basic assessment plus Markdown/HTML report only. | M7 |
| R6 | AI-generated code drifts from the architecture | High | High | `AI_DEVELOPMENT_GUIDE.md`, import-layering tests, small PRs, mandatory tests. | Continuous |
| R7 | PySide6 versions differ by distro (6.8 vs 6.10) | Medium | Medium | Support the lowest common version, test on every target in CI. | M2, M9 |
| R8 | Kali, Debian and Ubuntu packaging behaves differently | Medium | Medium | Packaging dry-run in spike S-003. Container-based install tests. | M1, M9 |
| R9 | Metasploit RPC differences across versions | Medium | Medium | Capability detection, version-tagged fixtures, supported-version policy. | M3 |
| R10 | Hostile data (banners, filenames, escape sequences) reaches the UI | Medium | High | Plain-text rendering, sanitizers, restricted terminal escape handling, fuzz tests. | M2 onward |
| R11 | Users misread the guardrails as a security boundary | Medium | Medium | Honest wording, persistent Console Mode banner. | M7 |
| R12 | Root-privilege needs (raw sockets, low ports) conflict with "never root" | Medium | Medium | Document limits. Optionally design a narrow polkit helper after v1.0. | M8 |
| R13 | Maintainer burnout and solo-maintainer bus factor | Medium | High | Realistic estimates, small milestones, documentation-first, contributor onboarding docs. | Continuous |
| R14 | Trademark objection to name/branding | Low | Medium | Descriptive use, non-affiliation notice, review before v1.0. | M10 |

---

## 5. MVP v0.1 acceptance criteria

**v0.1 is "Project foundation and desktop GUI". It does not talk to Metasploit.**

A release is accepted when **all** of the following are true:

1. `git clone`, create a virtual environment, `pip install -e ".[dev]"`, then `msf-nexus` (or `python -m msf_nexus`) opens a window on Kali, Debian 13 and Ubuntu 26.04.
2. The window has navigation for Dashboard, Console, Modules, Payloads, Sessions, Jobs, Assessments, Reports, Settings and Security Center. Pages other than Dashboard and Settings show a clearly labelled **"Planned – Not Implemented"** placeholder.
3. The Dashboard shows only facts it can really determine: application version, OS and distribution, architecture, Python and Qt versions. The Metasploit fields display **"Not checked yet – Planned for v0.2"**, not fake data.
4. `msf-nexus --version` prints the version and exits without opening a window.
5. The application refuses to start as root unless `--allow-root` is given, and prints why.
6. The application makes **no network connections** and starts **no subprocesses**.
7. Logging works: a rotating log file under the XDG state directory with mode 0600, no secrets.
8. An About dialog shows the version, licence placeholder, and the non-affiliation notice.
9. `ruff check`, `ruff format --check`, `mypy` and `pytest` all pass locally and in GitHub Actions.
10. At least these tests exist: version parsing, root-refusal, path helpers (XDG), main-window smoke test (pytest-qt, offscreen), import-layering test.
11. Documentation: README quick start verified on a clean machine, `ARCHITECTURE.md` and `CHANGELOG.md` updated, every placeholder labelled as such.
12. No credentials, tokens or machine-specific paths are committed.

---

## 6. License recommendation

**Resolved: the repository already contains a BSD 3-Clause `LICENSE` (copyright 2026 Karthikeyan V), and these documents have been aligned with it.** BSD-3-Clause was one of the acceptable options below (my first choice was Apache-2.0 for its patent grant). It matches Metasploit's own licence and is fully compatible with the stack. If the file was only GitHub's default template and you would prefer Apache-2.0, say so before the first code is merged. The analysis below is kept for the record.

### Key facts

- The Metasploit Framework is licensed under the **3-clause BSD license**, with a small number of third-party components under other licenses **(verified)**. MSF Nexus talks to Metasploit through RPC and a pseudo-terminal, as a **separate process**. It does not link to or copy Metasploit code, so Metasploit's licence does not flow into your code. If you ever copy Metasploit source, documentation text or data files into the repository, BSD attribution applies to those parts.
- **PySide6 is LGPL-3.0 (also available under GPL and commercial terms).** An Apache-2.0, BSD or MIT application may use it when it is dynamically loaded, which is the case when you depend on the distro's `python3-pyside6.*` packages. If you bundle PySide6 yourself, include its licence text and keep it replaceable.
- **PyQt6 is GPL-3.0 or commercial.** Using it would force GPL on your application or require a paid licence. This is the main licensing trap in this stack, which is why PySide6 is specified.
- Debian and Kali accept any DFSG-free licence for packages.

### Options

| Licence | Pros | Cons | Fit |
|---|---|---|---|
| **Apache-2.0** | Permissive, explicit patent grant, widely understood, compatible with LGPL libraries used dynamically | Not compatible with GPL-2.0-only code (not relevant here) | **Recommended** |
| BSD-3-Clause | Matches Metasploit, shortest text | No patent grant | Good alternative |
| MIT | Simplest | No patent grant, no trademark clause | Acceptable |
| GPL-3.0-or-later | Keeps all derivatives open | Discourages commercial or corporate contributions and reuse | Choose only if enforced openness matters more than adoption |

### Recommendation

Original recommendation: **Apache-2.0** (or BSD-3-Clause to mirror Metasploit, which is now the chosen licence). Pair the chosen licence with:

- **DCO sign-off** (`git commit -s`) instead of a CLA. It is lightweight and fits a solo-maintained project.
- A `THIRD_PARTY_NOTICES.md` (a `NOTICE` file is only needed for Apache-2.0).
- A trademark notice: "Not affiliated with, endorsed by or sponsored by Rapid7. Metasploit is a registered trademark of Rapid7."
- A note about AI-assisted contributions: contributors confirm they have the right to submit what they submit.

This is general information, not legal advice.

---

## 7. First development task: TASK-001

**Title:** Repository skeleton, tooling and "hello window"
**Milestone:** M1 – Project Foundation (finishing in M2)
**Estimated effort:** 1–2 weeks part-time
**Complexity:** Small-medium
**Depends on:** your approval of this plan (the BSD 3-Clause `LICENSE` is already in the repository)

### Objective

Create the smallest possible working project that proves the toolchain, the layering rules and the CI pipeline. After this task, every later task has a safe place to land.

### Prerequisites on your machine (Kali or Debian)

```bash
sudo apt update
sudo apt install git python3 python3-venv python3-pip \
  python3-pyside6.qtcore python3-pyside6.qtgui python3-pyside6.qtwidgets
```

Kali and recent Debian refuse system-wide `pip install` (PEP 668), so use a virtual environment that can see the distro's PySide6:

```bash
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
```

### Files to create

| File | Purpose |
|---|---|
| `pyproject.toml` | Package metadata, `src` layout, entry point `msf-nexus`, tool config (ruff, mypy, pytest), `dev` extra |
| `src/msf_nexus/__init__.py` | Holds `__version__` |
| `src/msf_nexus/__main__.py` | Enables `python -m msf_nexus` |
| `src/msf_nexus/main.py` | Argument parsing (`--version`, `--allow-root`), root check, logging setup |
| `src/msf_nexus/app.py` | Creates `QApplication`, shows main window |
| `src/msf_nexus/core/paths.py` | XDG config/data/state/runtime directory helpers with safe permissions |
| `src/msf_nexus/core/logging_setup.py` | Rotating file logger, mode 0600 |
| `src/msf_nexus/ui/main_window.py` | Window with sidebar and stacked pages |
| `src/msf_nexus/ui/pages/dashboard.py` | Shows real local facts only |
| `src/msf_nexus/ui/pages/placeholder.py` | Reusable "Planned — not implemented" page |
| `tests/unit/test_version.py` | Version string and `--version` behaviour |
| `tests/unit/test_paths.py` | XDG paths and permissions |
| `tests/unit/test_root_guard.py` | Refuses root without the override |
| `tests/ui/test_main_window.py` | Window opens, navigation works (pytest-qt, offscreen) |
| `tests/unit/test_layering.py` | `domain` imports nothing from `ui`, `integration` and `storage` do not import `ui` |
| `.github/workflows/ci.yml` | Lint, type-check, test, pip-audit, on Debian 13 and Ubuntu 26.04 containers |
| `.github/PULL_REQUEST_TEMPLATE.md` | Checklist from CONTRIBUTING.md |

The documentation files from this planning package (README, ARCHITECTURE, ROADMAP, SECURITY, CONTRIBUTING, AI_DEVELOPMENT_GUIDE, CHANGELOG, `.gitignore`) are committed first, in a separate pull request, so TASK-001 builds on approved documents.

### Implementation steps

1. Create branch `feature/project-skeleton`.
2. Write `pyproject.toml` and the package skeleton. Confirm `python -c "import msf_nexus"` works.
3. Implement `main.py` with `--version` (no Qt import before the version is printed, so it works headless).
4. Implement the root guard and its test.
5. Implement `core/paths.py` and `core/logging_setup.py` with tests. Directories 0700, files 0600.
6. Implement the main window with the sidebar and placeholders. Keep widgets thin. No business logic in `ui/`.
7. Implement the Dashboard from real local facts: `platform`, `/etc/os-release`, `PySide6.__version__`, Python version.
8. Add the layering test.
9. Add CI. Pin third-party GitHub Actions by commit SHA. Give the workflow `permissions: contents: read`.
10. Run everything locally, push, open a pull request, wait for green CI.

### Commands to verify

```bash
pip install -e ".[dev]"
msf-nexus --version
QT_QPA_PLATFORM=offscreen pytest -q
ruff check . && ruff format --check .
mypy src
pip-audit
msf-nexus          # opens the window on your desktop
```

### Expected results

- `msf-nexus --version` prints one line, for example `msf-nexus 0.1.0.dev0`, and exits with status 0.
- Running `msf-nexus` as root prints an explanation and exits non-zero.
- `pytest` reports all tests passing. `ruff` and `mypy` report no errors.
- The window shows the sidebar. Dashboard shows real OS and version data. Every other page shows the "Planned — not implemented" label.

### Acceptance criteria

All of the MVP v0.1 items that are within TASK-001's scope (§5, items 1–10 and 12), plus a green GitHub Actions run on the pull request.

### Out of scope for TASK-001

Anything that detects, starts or contacts Metasploit. No network. No subprocesses. No SQLite yet.

### Rollback

The work lives on one feature branch. If anything goes wrong, delete the branch. `main` is never touched until CI passes and you merge.

### Prompt to give your AI assistant

> Read `ARCHITECTURE.md` and `AI_DEVELOPMENT_GUIDE.md` first. Implement TASK-001 from `docs/PLANNING_REVIEW.md` §7 only. Work in small steps and show me each file with its path. Do not add dependencies beyond those listed in the task. Do not touch Metasploit. For every file, tell me how to test it and what output to expect.

### Spike S-001 runs in parallel (not application code)

While TASK-001 is reviewed, run **Spike S-001: RPC and PTY feasibility** as a throwaway script under `spikes/` (never imported by the app). It answers the open questions in ARCHITECTURE §4 on a real Kali machine and produces a short findings note in `docs/adr/`. Its result confirms or changes the architecture before the integration layer is written.

---

## 8. Decisions that need your approval

1. ~~Licence~~ Resolved: BSD-3-Clause, already in the repository.
2. Milestone renaming and reordering (INITIAL_ISSUES.md).
3. Tiered v1.0 scope (ROADMAP.md) that defers PDF export, a findings editor and advanced evidence handling.
4. `Architecture: all` packaging and distro-packaged PySide6 as the packaging baseline.
5. Single-instance RPC-plus-PTY design as the working hypothesis, subject to spike S-001.
6. Console Mode honesty banner and the "refuse to run as root by default" rule.
7. DCO sign-off for contributions.
