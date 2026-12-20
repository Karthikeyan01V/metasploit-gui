# Initial GitHub Milestones, Labels and Issues

> **Status: proposal.** Nothing here has been created on GitHub. After you approve, issues can be created by hand from this list, or with `scripts/create_github_issues.py` (dry run by default). See `docs/GITHUB_SETUP_GUIDE.md` step 8.
>
> IDs such as `NX-001` are internal references. GitHub will assign its own numbers.

## 1. Proposed changes to your milestone list

Your milestone names are kept, with three adjustments so that the milestone order matches the release order (the console belongs in v0.3, before the configuration engine in v0.4):

| Milestone | Your name | Proposed name | Release |
|---|---|---|---|
| M1 | Project Foundation | **Project Foundation** (includes spikes S-001 to S-003) | v0.1 |
| M2 | GUI Foundation | **GUI Foundation** | v0.1 |
| M3 | Metasploit Integration | **Metasploit Integration** | v0.2 |
| M4 | Module Explorer | **Module Explorer and Console** *(console moved here from M6)* | v0.3 |
| M5 | Dynamic Configuration Engine | **Dynamic Configuration Engine** | v0.4 |
| M6 | Console and Framework Management | **Framework Management, Sessions and Jobs** | v0.5 |
| M7 | Advanced Features | **Assessments, Policy Gate and Reports** | v0.6 |
| M8 | Security Hardening | **Security Hardening** | v0.7 |
| M9 | Debian Packaging | **Debian Packaging and Compatibility** | v0.8–v0.9 |
| M10 | Public v1.0 Release | **Public v1.0 Release** | v1.0 |

## 2. Labels

| Group | Labels |
|---|---|
| Type | `type:feature`, `type:bug`, `type:docs`, `type:security`, `type:spike`, `type:refactor`, `type:test`, `type:packaging`, `type:ci` |
| Area | `area:ui`, `area:services`, `area:integration`, `area:security`, `area:storage`, `area:core`, `area:packaging`, `area:docs` |
| Status | `status:planned`, `status:prototype`, `status:blocked`, `status:needs-decision` |
| Priority | `priority:must`, `priority:should`, `priority:could` |
| Effort | `effort:S`, `effort:M`, `effort:L`, `effort:XL` |
| Contributor | `good first issue`, `help wanted`, `ai-friendly` |

`ai-friendly` marks issues that are small, self-contained and have clear acceptance criteria.

## 3. Branch protection (do this before any code)

- Require pull requests into `main`. No direct pushes.
- Require passing status checks (lint, types, tests, audit) once CI exists.
- Require at least one review (for a solo maintainer: self-review plus an AI reviewer is a convention, not an enforcement).
- Require signed or DCO-signed commits.
- Enable: Private vulnerability reporting, Dependabot alerts, secret scanning with push protection, CodeQL.
- Turn on two-factor authentication, preferably with a hardware key, on the maintainer account.

## 4. Issues by milestone

Format: **ID · title** · labels · what it delivers · acceptance criteria.

### M1 — Project Foundation (v0.1)

**NX-001 · Merge initial documentation set** · `type:docs` `priority:must` `effort:S`
README, ARCHITECTURE, ROADMAP, SECURITY, CONTRIBUTING, AI_DEVELOPMENT_GUIDE, CHANGELOG, `.gitignore`, `docs/`.
*Accepts when:* the maintainer approves, Mermaid diagrams render on GitHub, no secrets, links work.

**NX-002 · Licence notices and trademark statement** · `type:docs` `priority:must` `effort:S`
The repository already has a BSD 3-Clause `LICENSE`. Add `THIRD_PARTY_NOTICES.md` when the first dependency is adopted, keep the README licence section accurate, and keep the non-affiliation trademark notice in the README and About dialog.
*Accepts when:* README states the licence, the trademark notice is present, and `THIRD_PARTY_NOTICES.md` exists once there are dependencies to list.

**NX-003 · Configure repository settings and branch protection** · `type:ci` `priority:must` `effort:S`
Section 3 above.
*Accepts when:* direct pushes to `main` are rejected and the security features are enabled.

**NX-004 · Create labels, milestones and issue and pull request templates** · `type:docs` `priority:must` `effort:S`
*Accepts when:* all labels and milestones exist and templates appear when creating issues and pull requests.

**NX-005 · TASK-001: Repository skeleton, tooling and hello window** · `type:feature` `area:ui` `priority:must` `effort:M` `ai-friendly`
See `docs/PLANNING_REVIEW.md` §7.
*Accepts when:* MVP v0.1 items 1–10 and 12 are met and CI is green.

**NX-006 · CI pipeline: lint, types, tests, dependency audit, CodeQL** · `type:ci` `priority:must` `effort:M`
Third-party actions pinned by SHA, read-only default permissions, Debian 13 and Ubuntu 26.04 containers.
*Accepts when:* a deliberately failing test turns the build red and blocks merging.

**NX-007 · Spike S-001: RPC and PTY single-instance feasibility** · `type:spike` `area:integration` `priority:must` `effort:M`
Answer the ten questions in ARCHITECTURE §4 on Kali and on a Rapid7 install. Record real RPC fixtures.
*Accepts when:* an ADR states the decision, the evidence, and any changes to the architecture.

**NX-008 · Spike S-002: terminal widget evaluation** · `type:spike` `area:ui` `priority:must` `effort:M`
Compare `pyte` plus custom painting with `xterm.js` in QtWebEngine against the criteria in ARCHITECTURE §4.
*Accepts when:* an ADR records the decision and a prototype shows the `msfconsole` banner and tab completion.

**NX-009 · Spike S-003: Debian packaging dry run** · `type:spike` `area:packaging` `priority:must` `effort:M`
A minimal package depending on distro PySide6, installed and launched on Debian 13, Ubuntu 24.04, Ubuntu 26.04 and Kali.
*Accepts when:* an ADR states the packaging baseline and per-distro availability of each dependency.

**NX-010 · Create `docs/adr/` with an ADR template** · `type:docs` `priority:should` `effort:S` `good first issue`

### M2 — GUI Foundation (v0.1)

**NX-011 · Main window, navigation and theme (light and dark)** · `type:feature` `area:ui` `priority:must` `effort:M`
*Accepts when:* all ten sections are reachable by keyboard and mouse, themes follow the system setting.

**NX-012 · Dashboard v0: local system facts only** · `type:feature` `area:ui` `priority:must` `effort:S`
*Accepts when:* shows real OS, architecture, Python, Qt and app version. Metasploit fields say "not checked yet".

**NX-013 · Root guard and refusal message** · `type:security` `area:core` `priority:must` `effort:S`
*Accepts when:* running as root exits with an explanation unless `--allow-root` is passed, with tests.

**NX-014 · XDG paths and secure file helpers** · `type:security` `area:core` `priority:must` `effort:S`
*Accepts when:* directories are 0700, files 0600, symlink-safe creation, with tests.

**NX-015 · Logging with redaction filter** · `type:security` `area:core` `priority:must` `effort:S`
*Accepts when:* rotating log, 0600, a test proves secret-like values never appear.

**NX-016 · Import-layering test** · `type:test` `priority:must` `effort:S` `ai-friendly`
*Accepts when:* the test fails if `ui` imports `integration` or `storage`, or `domain` imports another project package.

### M3 — Metasploit Integration (v0.2)

**NX-017 · Framework detector** · `type:feature` `area:integration` `priority:must` `effort:M`
Allow-listed locations (Kali, Rapid7), path validation, version query with fixed arguments and timeout.
*Accepts when:* finds both layouts, rejects world-writable paths, never uses `shell=True`, with tests using fake directory trees.

**NX-018 · `FrameworkBackend` interface and domain models** · `type:feature` `area:integration` `priority:must` `effort:M`
*Accepts when:* AttachedBackend and ManagedDaemonBackend can be added without changing callers.

**NX-019 · RPC client (MessagePack) with typed responses** · `type:feature` `area:integration` `priority:must` `effort:L`
Strict size limits, timeouts, token handling, error mapping.
*Accepts when:* works against the fake server and a real framework, no raw dicts leave the layer.

**NX-020 · Fake RPC server and recorded fixtures** · `type:test` `area:integration` `priority:must` `effort:M`
*Accepts when:* the unit suite runs without Metasploit installed.

**NX-021 · Framework supervisor: start, health check, restart, clean shutdown** · `type:feature` `area:integration` `priority:must` `effort:L`
Per-launch credential, listener-ownership verification, escalating shutdown signals.
*Accepts when:* no orphaned processes after quit or crash, credentials absent from `/proc/<pid>/cmdline` (tested).

**NX-022 · First-launch wizard** · `type:feature` `area:ui` `priority:must` `effort:L`
*Accepts when:* the ten checks in ARCHITECTURE §6 run, the wizard never downloads or modifies Metasploit, and failure states give actionable guidance.

**NX-023 · Dashboard and Settings show real framework status** · `type:feature` `area:ui` `priority:must` `effort:M`
*Accepts when:* version, database status and RPC health are displayed with correct Degraded and Limited states.

**NX-024 · Integration test job against a real framework container** · `type:ci` `area:integration` `priority:should` `effort:M`

### M4 — Module Explorer and Console (v0.3)

**NX-025 · PTY manager** · `type:feature` `area:integration` `priority:must` `effort:M`
Spawn, non-blocking read, write, resize (`TIOCSWINSZ`), process-group termination.
*Accepts when:* tested with a scripted child process and with `msfconsole`.

**NX-026 · Terminal view widget** · `type:feature` `area:ui` `priority:must` `effort:XL`
Per the S-002 decision. Scrollback, selection, copy and paste, resize, ANSI colours, history.
*Accepts when:* conformance tests pass and the escape-sequence allow-list blocks clipboard, title and hyperlink sequences.

**NX-027 · Console page and Console Mode banner** · `type:feature` `area:ui` `priority:must` `effort:M`
Banner states that Console Mode is the real `msfconsole`, unrestricted by GUI guardrails.
*Accepts when:* reconnect and error handling work, with a documented tested-features list.

**NX-028 · Module catalogue service and SQLite metadata cache** · `type:feature` `area:services` `priority:must` `effort:L`
Keyed by framework version and install path. Lazy detail loading.
*Accepts when:* nothing is hardcoded, and the cache invalidates on framework change.

**NX-029 · Module Explorer UI: search, filters, detail view** · `type:feature` `area:ui` `priority:must` `effort:L`
*Accepts when:* the full catalogue stays responsive, descriptions render as plain text.

**NX-030 · Payload Browser** · `type:feature` `area:ui` `priority:must` `effort:M`
Platform, architecture, description and compatibility metadata.

**NX-031 · Plain-text rendering and sanitizer library** · `type:security` `area:security` `priority:must` `effort:M`
*Accepts when:* property tests show control characters and markup never reach rich-text widgets.

### M5 — Dynamic Configuration Engine (v0.4)

**NX-032 · Option and module descriptors, `OptionTypeRegistry`** · `type:feature` `area:services` `priority:must` `effort:L`
*Accepts when:* every recorded option type maps to a field, and unknown types degrade to a warned text field.

**NX-033 · Form builder** · `type:feature` `area:ui` `priority:must` `effort:L`
Required, Optional and Advanced groups, search, reset to framework default.

**NX-034 · Validator pipeline** · `type:feature` `area:services` `priority:must` `effort:L`
Field, cross-field and policy stages. Rejects control characters in console-bound values.

**NX-035 · Dependent options: payload, target and action changes** · `type:feature` `area:services` `priority:must` `effort:L`
*Accepts when:* values the user typed are preserved where the option still exists.

**NX-036 · Configuration preview, redaction and resource-script export** · `type:feature` `area:services` `priority:must` `effort:M`
*Accepts when:* secret-looking options are redacted by default and the preview never contacts a target.

**NX-037 · Engine test corpus: 50 or more recorded modules** · `type:test` `priority:must` `effort:M`

### M6 — Framework Management, Sessions and Jobs (v0.5)

**NX-038 · Sessions page (read-only)** · `type:feature` `area:ui` `priority:must` `effort:M`
*Accepts when:* sessions created in the console appear in the GUI.

**NX-039 · Jobs page with safe stop** · `type:feature` `area:ui` `priority:must` `effort:M`

**NX-040 · Confirmation dialogs for stop and kill, with audit entries** · `type:security` `priority:must` `effort:S`

**NX-041 · Settings and diagnostics page** · `type:feature` `area:ui` `priority:should` `effort:M`

### M7 — Assessments, Policy Gate and Reports (v0.6)

**NX-042 · SQLite schema and migrations** · `type:feature` `area:storage` `priority:must` `effort:M`

**NX-043 · Assessment service and UI (scope, notes, activity)** · `type:feature` `priority:must` `effort:L`
Mapped to a Metasploit workspace.

**NX-044 · Scope engine** · `type:security` `area:security` `priority:must` `effort:L`
*Accepts when:* property tests pass, unresolvable target syntax is blocked with an explanation.

**NX-045 · Policy gate** · `type:security` `area:security` `priority:must` `effort:L`
*Accepts when:* a test proves no route from `ui` or `services` to an active action avoids the gate.

**NX-046 · Tamper-evident audit log** · `type:security` `area:security` `priority:must` `effort:M`

**NX-047 · Guarded module check and run (Lab mode) with output streaming** · `type:feature` `priority:must` `effort:XL`
Hidden RPC console per run. Off by default, enabled per assessment.

**NX-048 · Markdown and HTML report export** · `type:feature` `priority:must` `effort:L`

**NX-049 · PDF export and structured findings editor** · `type:feature` `priority:should` `effort:L`

### M8 — Security Hardening (v0.7)

**NX-050 · Security Center page** · `type:feature` `area:ui` `priority:must` `effort:M`

**NX-051 · Threat-model review and gap closure (T-01 to T-20)** · `type:security` `priority:must` `effort:L`

**NX-052 · Fuzz and property test expansion** · `type:test` `priority:must` `effort:M`

**NX-053 · AppArmor profile (complain mode) and log review** · `type:security` `area:packaging` `priority:should` `effort:M`

**NX-054 · SBOM generation and dependency review** · `type:security` `type:ci` `priority:must` `effort:S`

### M9 — Debian Packaging and Compatibility (v0.8–v0.9)

**NX-055 · `debian/` packaging** · `type:packaging` `priority:must` `effort:L`
*Accepts when:* `lintian` is clean or every warning is justified.

**NX-056 · Container install tests on every supported distribution** · `type:ci` `priority:must` `effort:M`

**NX-057 · Release workflow: build, checksum, sign, SBOM** · `type:ci` `type:security` `priority:must` `effort:M`

**NX-058 · Upgrade and removal tests** · `type:packaging` `priority:must` `effort:S`

**NX-059 · Release-candidate test round and bug triage** · `priority:must` `effort:L`

### M10 — Public v1.0 Release

**NX-060 · User documentation and supported-platform matrix** · `type:docs` `priority:must` `effort:M`

**NX-061 · Trademark and branding review** · `type:docs` `status:needs-decision` `priority:must` `effort:S`

**NX-062 · v1.0 release, announcement and status-label audit** · `priority:must` `effort:S`

## 5. First three issues to open

1. **NX-001** (documentation set), then **NX-002** (licence notices).
2. **NX-007** (S-001), because its result can change the architecture.
3. **NX-005** (TASK-001) in parallel once the documentation is merged.
