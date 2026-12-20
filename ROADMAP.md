# MSF Nexus Roadmap

> **Status: plan (pre-alpha).** Everything below is **Planned** until it is built, tested and labelled otherwise. Dates are estimates, not promises.

## How to read this roadmap

- **Complexity:** S (days), M (1–2 weeks), L (3–4 weeks), XL (more than a month).
- **Estimates** assume **one developer working 10–15 hours per week**, relying heavily on AI assistance, who is new to professional software maintenance. Full-time work would be roughly 2–3 times faster. Add 30–50% contingency. These are planning figures, not guarantees.
- Each release ends with: all tests green, documentation updated, `CHANGELOG.md` updated, status labels honest.

## Scope tiers for v1.0 (recommended)

| Tier | Contents |
|---|---|
| **Must** (v1.0) | Dashboard, integrated console, Module Explorer, Payload Browser, dynamic configuration engine with preview, Settings, Security Center (basic), read-only Sessions and Jobs with safe stop/kill, basic Assessments (scope, notes, activity history), guarded execution in Lab mode, Markdown and HTML reports, Debian package, CI, documentation |
| **Should** (v1.0 if time allows, otherwise v1.1) | PDF export (via Qt's PDF writer), structured findings editor, evidence attachments |
| **Could** (v1.x) | Session interaction beyond read-only, JSON-RPC backend, optional encryption at rest, signed APT repository, polkit helper for privileged tasks, additional distributions |

The reason for the tiers: the brief contains three products (a console and metadata browser, a form engine, and a case-management platform). The first two are the core value and get full effort. The third is deliberately small in v1.0.

## Release overview

| Version | Theme | Milestone(s) | Estimate (weeks, part-time) |
|---|---|---|---|
| Spikes | De-risk before building | M1 | 2–3 |
| v0.1 | Project foundation and desktop GUI | M1, M2 | 4–6 |
| v0.2 | Framework detection and RPC integration | M3 | 4–6 |
| v0.3 | Console and Module Explorer, Payload Browser | M4 | 6–9 |
| v0.4 | Dynamic configuration engine | M5 | 5–8 |
| v0.5 | Framework management, Sessions, Jobs | M6 | 4–6 |
| v0.6 | Assessments, policy gate, guarded execution, reports | M7 | 6–9 |
| v0.7 | Security hardening | M8 | 4–6 |
| v0.8 | Debian packaging and compatibility | M9 | 4–6 |
| v0.9 | Release candidate | M9–M10 | 3–4 |
| v1.0 | Public stable release | M10 | 1–2 |
| **Total** | | | **about 43–66 weeks (roughly 10–15 months part-time)** |

---

## Spikes (inside M1, throwaway code under `spikes/`)

| ID | Question | Output |
|---|---|---|
| **S-001** | Does the single-instance design work: `msfconsole` under a PTY loading `msgrpc` from a resource script, credentials from the environment, loopback only? Answers the ten questions in ARCHITECTURE §4. | ADR plus recorded RPC fixtures |
| **S-002** | Which terminal widget: `pyte` plus custom painting, or `xterm.js` in QtWebEngine? | ADR with criteria and decision |
| **S-003** | Does a minimal `.deb` that depends on distro PySide6 install and run on Debian 13, Ubuntu 24.04 LTS, Ubuntu 26.04 LTS and Kali? | ADR on packaging baseline |

Complexity: M each. Risk: they may change the architecture. That is their purpose.

---

## v0.1 — Project foundation and desktop GUI

**Features:** main window, navigation, Dashboard with real local facts only, placeholder pages, Settings stub, About dialog, root guard, logging.
**Tasks:** repository skeleton, `pyproject.toml`, packaging of the Python project, XDG path helpers, logging, CI (lint, types, tests, audit), pull request template, layering test.
**Depends on:** approved plan.
**Complexity:** M.
**Tests:** unit (version, paths, root guard), UI smoke (pytest-qt, offscreen), layering.
**Acceptance criteria:** see `docs/PLANNING_REVIEW.md` §5.
**Deliverables:** runnable app skeleton, green CI, updated docs.
**Risks:** PySide6 version differences (R7), AI drift (R6).

## v0.2 — Framework detection and RPC integration

**Features:** first-launch wizard, framework detector, supervisor, RPC client, Dashboard shows real framework version and backend health, Settings shows framework path and RPC health.
**Tasks:** `FrameworkBackend` interface, AttachedBackend, fake RPC server and fixtures, credential handling and listener ownership check, health checks, clean shutdown, diagnostics view.
**Depends on:** S-001 result.
**Complexity:** L.
**Tests:** unit with fake server, integration against a real framework container, IPC security tests (no credential in `cmdline`, loopback bind), crash and restart tests.
**Acceptance criteria:** on Kali and on a Rapid7 install the wizard locates the framework, starts it with consent, verifies RPC, and shows version and health. Killing the framework shows a Degraded state and offers retry. Quitting leaves no orphan processes. Credentials appear in no log and no process list.
**Deliverables:** working detection and RPC link, ADR for the backend, recorded fixtures.
**Risks:** R1, R9, R12.

## v0.3 — Console, Module Explorer and Payload Browser

**Features:** integrated `msfconsole`, module list and search, filters by category, module detail pages (description, references, platforms, architectures, options as read-only metadata), payload browser with compatibility information.
**Tasks:** PTY manager, `TerminalView` implementation, resize and history support, escape-sequence allow-list, Qt model/view for thousands of modules, lazy detail loading, SQLite metadata cache keyed by framework version, Console Mode banner.
**Depends on:** v0.2, S-002 result.
**Complexity:** XL.
**Tests:** terminal conformance tests (colours, resize, tab completion, paging), fuzz tests on the escape filter, model tests, performance test with a full module list.
**Acceptance criteria:** the console reproduces the `msfconsole` banner, colours, command history and tab completion and survives resize. The module list stays responsive with the full installed catalogue. All module data comes from the framework. Nothing is hardcoded. Console compatibility is documented with a tested-features list, with no claim beyond it.
**Deliverables:** usable console and browser.
**Risks:** R2, R10.

## v0.4 — Dynamic configuration engine

**Features:** metadata-driven forms for any module, required/optional/advanced grouping, validation, dependent-option refresh, configuration preview and export as a resource script, payload compatibility.
**Tasks:** descriptors and `OptionTypeRegistry`, validator pipeline, `FormBuilder`, `ConfigSession`, preview and redaction, tests per option type.
**Depends on:** v0.3.
**Complexity:** XL.
**Tests:** table-driven tests over recorded real option definitions for many modules, property tests for validators, UI tests for form generation, redaction tests.
**Acceptance criteria:** the same engine renders forms for at least 50 recorded modules across all categories without per-module code. Defaults are exactly those the framework reports. Required-but-empty blocks the Review step. Unknown option types degrade safely. Nothing is sent to a target.
**Deliverables:** configuration and preview workflow.
**Risks:** R3, R4.

## v0.5 — Framework management, Sessions and Jobs

**Features:** Settings and diagnostics (framework path, version, database status, RPC health), read-only Sessions list with metadata, Jobs list with status, safe job stop and session kill with confirmation.
**Tasks:** RPC wrappers for sessions and jobs, polling and refresh model, confirmation dialogs, audit entries for stop and kill.
**Depends on:** v0.2.
**Complexity:** M–L.
**Tests:** fake server and real-framework tests, confirmation flow tests.
**Acceptance criteria:** sessions and jobs created in the console appear in the GUI (verifies the single-instance design). Stop and kill require confirmation and are audited. No session input or output is exposed yet.
**Deliverables:** operational visibility.
**Risks:** R1.

## v0.6 — Assessments, policy gate, guarded execution and reports

**Features:** assessments with scope, notes and activity history, mapping to a Metasploit workspace, policy gate (scope matching, confirmation, audit), guarded module `check` and `run` in **Lab mode**, Markdown and HTML reports.
**Tasks:** SQLite schema and migrations, assessment service, scope engine, policy gate, tamper-evident audit log, hidden-console execution output streaming, report generator.
**Depends on:** v0.4 and v0.5.
**Complexity:** XL.
**Tests:** scope matching property tests, gate-bypass tests (no path from `ui` to active actions without the gate), audit-chain verification, report golden files.
**Acceptance criteria:** with no active assessment, active actions are refused. Targets outside scope are refused. Unresolvable target syntax is refused with an explanation. Every active action produces an audit entry before it runs. Console Mode shows its unrestricted-mode notice. Execution is off by default and enabled per assessment.
**Deliverables:** assessment workflow and first guarded execution.
**Risks:** R4, R5, R11.

## v0.7 — Security hardening

**Features:** Security Center (permissions, RPC status, audit log viewer, dependency health, AppArmor status), AppArmor profile in complain mode, full threat-model review.
**Tasks:** permission validators, secret-redaction audit, CodeQL and fuzz expansion, dependency review, SBOM, penetration-style review of IPC and file handling, fix findings.
**Depends on:** v0.6.
**Complexity:** L.
**Tests:** security suite from THREAT_MODEL §7.
**Acceptance criteria:** every threat T-01 to T-20 has either a passing test, a documented residual-risk entry, or an open issue with an owner. No high-severity findings remain open.
**Deliverables:** updated threat model, hardened release.
**Risks:** R10, R12.

## v0.8 — Debian packaging and compatibility testing

**Features:** `.deb`, desktop entry, icons, man page, DEP-5 copyright, AppArmor profile packaged, supported-platform matrix.
**Tasks:** `debian/` directory, container build and install tests (Debian 13, Ubuntu 24.04 and 26.04 if viable, Kali), `lintian`, upgrade and removal tests, release workflow, signed artifacts.
**Depends on:** v0.7, S-003.
**Complexity:** L.
**Acceptance criteria:** `sudo apt install ./msf-nexus_<version>-1_all.deb` succeeds on every supported distribution in CI, `msf-nexus` launches, removal leaves no files outside user data, `lintian` is clean or every remaining warning is justified.
**Risks:** R7, R8.

## v0.9 — Release candidate

**Tasks:** feature freeze, documentation pass, accessibility pass, performance pass, external review by at least one independent tester per supported distribution, bug fixing only.
**Acceptance criteria:** no known high or critical issues, user documentation complete, release notes drafted.

## v1.0 — Public stable release

**Tasks:** tag, build, sign, publish, announce. Status labels updated to Stable only for features that passed their acceptance criteria on supported platforms.
**Acceptance criteria:** all Must-tier items complete. Supported platforms listed explicitly. Known limitations listed honestly.

---

## Dependencies between phases

```mermaid
flowchart LR
    SP["Spikes S-001 to S-003"] --> V1["v0.1 Foundation"]
    SP --> V2["v0.2 RPC integration"]
    V1 --> V2
    V2 --> V3["v0.3 Console and browser"]
    V3 --> V4["v0.4 Configuration engine"]
    V2 --> V5["v0.5 Sessions and jobs"]
    V4 --> V6["v0.6 Assessments, gate, reports"]
    V5 --> V6
    V6 --> V7["v0.7 Hardening"]
    V7 --> V8["v0.8 Packaging"]
    SP --> V8
    V8 --> V9["v0.9 Release candidate"]
    V9 --> V10["v1.0"]
```

## Top risks (full register in docs/PLANNING_REVIEW.md §4)

R1 single-instance design, R2 terminal widget quality, R3 option dependencies, R5 scope creep, R6 AI-generated code drift, R8 multi-distro packaging, R13 maintainer capacity.

## Rules of engagement for the roadmap

- A feature moves to **Stable** only when its acceptance criteria pass on every supported platform.
- Placeholders, prototypes and experiments are always labelled in the UI and the documentation.
- If a spike or a milestone contradicts the architecture, update `ARCHITECTURE.md` and add an ADR before writing more code.
- Re-plan at the end of every milestone using what was actually learned.
