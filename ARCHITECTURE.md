# MSF Nexus Architecture

> **Status: design proposal (pre-alpha).** Nothing described here is implemented yet unless it is explicitly marked *implemented*. Items marked **(validate in spike)** are working hypotheses that must be proven on a real Metasploit installation before code depends on them.

MSF Nexus is a native Linux desktop front-end for an **existing** Metasploit Framework installation. It does not reimplement, bundle or modify Metasploit. The installed framework is always the authoritative source of module metadata, option definitions and defaults.

## Contents

1. [Design principles](#1-design-principles)
2. [Layered architecture](#2-layered-architecture)
3. [Architecture diagrams](#3-architecture-diagrams)
4. [Decision: RPC versus PTY](#4-decision-rpc-versus-pty)
5. [Dynamic configuration engine](#5-dynamic-configuration-engine)
6. [First-launch automation](#6-first-launch-automation)
7. [Debian packaging and updates](#7-debian-packaging-and-updates)
8. [Repository structure](#8-repository-structure)
9. [Concurrency model](#9-concurrency-model)
10. [Local data locations](#10-local-data-locations)
11. [Status labels](#11-status-labels)

---

## 1. Design principles

1. **The framework is the source of truth.** No hand-maintained module catalogue. No hardcoded universal defaults such as port 4444. Every default, choice list and constraint comes from the installed Metasploit.
2. **One framework instance.** The console and the structured API must see the same sessions and jobs.
3. **Least privilege.** The GUI runs as a normal user and refuses to run as root by default.
4. **Mandatory policy gate.** Every active action passes through one code path that checks scope, requires confirmation and writes an audit entry. There is no second path.
5. **Honest guardrails.** Console Mode is the real `msfconsole` and is outside the gate. The UI says so.
6. **Target-supplied data is hostile.** Banners, hostnames, filenames and session output are rendered as plain text and sanitised.
7. **No secrets on command lines, in logs, in config examples or in source control.**
8. **Typed boundaries.** The integration layer returns domain objects, never raw dictionaries.
9. **Small dependency set.** Prefer Debian-packaged libraries. Each new dependency needs an ADR.
10. **Testable without Metasploit.** A fake RPC server and recorded fixtures cover most logic. Real-framework tests are a separate suite.

---

## 2. Layered architecture

The six layers from the project brief are kept, with two refinements: the **policy gate sits in the call path** rather than beside it, and **cross-cutting utilities** (`core`) are separate from the layers.

| Layer | Python package | Responsibility | May import |
|---|---|---|---|
| Presentation | `ui` | Windows, pages, dynamic forms, terminal view, Qt models | `services`, `domain`, `core` |
| Application | `services` | Use cases, orchestration, validation, app state | `domain`, `integration`, `security`, `storage`, `core` |
| Security | `security` | Policy gate, scope engine, audit log, secret handling, sanitizers | `domain`, `core` |
| Integration | `integration` | Framework detector, supervisor, RPC client, PTY manager | `domain`, `core` |
| Persistence | `storage` | SQLite repositories and migrations | `domain`, `core` |
| Domain | `domain` | Pure data classes and rules (no I/O, no Qt) | nothing |
| Cross-cutting | `core` | Paths, logging, errors, settings plumbing | standard library only |
| Framework | external | Metasploit Framework (Ruby) | — |
| Operating system | external | Kali, Debian, Ubuntu, AppArmor, apt | — |

**Dependency rules (enforced by an automated test):**

- `ui` never imports `integration` or `storage` directly.
- `domain` imports nothing from the rest of the project.
- `services` may use `QtCore` (signals, threads) but never `QtWidgets` or `QtGui`.
- The only route to an *active* framework action is `services` → `security.policy` → `integration`.

An **active action** is anything that changes framework state or touches a target: executing or checking a module, generating a payload, writing to a session, stopping a job or killing a session. Read-only actions (list modules, read metadata, list jobs) do not need the gate but are still logged at debug level.

---

## 3. Architecture diagrams

All diagrams use Mermaid and render natively on GitHub.

### 3.1 Overall system architecture

```mermaid
flowchart TB
    OP["Operator<br/>normal user account"]

    subgraph NEXUS["MSF Nexus process - Python and PySide6"]
        UI["Presentation<br/>PySide6 windows and widgets"]
        SVC["Application layer<br/>services and controllers"]
        GATE["Policy gate<br/>scope, confirmation, audit"]
        INT["Integration layer<br/>RPC client, PTY manager, detector"]
        STORE[("Local store<br/>SQLite")]
    end

    subgraph MSF["Metasploit Framework process - Ruby"]
        CON["msfconsole"]
        RPC["msgrpc plugin<br/>127.0.0.1 only"]
        MODS["Module system<br/>sessions and jobs"]
    end

    PG[("PostgreSQL<br/>framework database")]
    OS["Operating system<br/>Linux, AppArmor, apt"]

    OP --> UI
    UI --> SVC
    SVC --> GATE
    GATE --> INT
    SVC --> STORE
    INT -- "MessagePack RPC over loopback" --> RPC
    INT -- "PTY" --> CON
    CON --> MODS
    RPC --> MODS
    MODS --> PG
    NEXUS -.-> OS
    MSF -.-> OS
```

**In plain language:** you work in the MSF Nexus window. Your clicks become requests handled by *services*. Anything that could affect a target must pass the *policy gate*. The *integration layer* then talks to Metasploit in two ways: structured requests over a local-only RPC connection, and a terminal connection for the real console. Both reach the same Metasploit process. Metasploit keeps using its own PostgreSQL database. MSF Nexus keeps only its own notes and settings in a small local SQLite file.

### 3.2 Application component architecture

```mermaid
flowchart LR
    subgraph ui["ui"]
        PAGES["pages"]
        FORMS["dynamic forms"]
        TERM["terminal view"]
        MODELS["Qt models"]
    end
    subgraph services["services"]
        CAT["catalog service"]
        CFG["configuration service"]
        SES["session and job service"]
        ASM["assessment service"]
        REP["report service"]
    end
    subgraph security["security"]
        POL["policy gate"]
        SCOPE["scope engine"]
        AUD["audit log"]
        SEC["secret handling"]
        SAN["sanitizers"]
    end
    subgraph integration["integration"]
        DET["framework detector"]
        SUP["framework supervisor"]
        RPC["RPC client"]
        PTY["PTY manager"]
    end
    subgraph storage["storage"]
        DB["SQLite repositories"]
    end
    subgraph domain["domain"]
        DOM["pure data models and rules"]
    end

    ui --> services
    ui --> domain
    services --> security
    services --> integration
    services --> storage
    services --> domain
    security --> domain
    integration --> domain
    storage --> domain
```

**In plain language:** arrows show who may call whom. The window code (`ui`) can only talk to `services`. Only `services` may reach the framework or the database. This keeps screens simple and makes every rule testable without opening a window. It also gives AI assistants a clear boundary to respect.

### 3.3 Metasploit RPC communication

```mermaid
sequenceDiagram
    autonumber
    participant UI as UI
    participant SVC as Services
    participant SUP as Framework supervisor
    participant RPC as RPC client
    participant MSF as msfconsole with msgrpc

    UI->>SVC: open application
    SVC->>SUP: start framework
    SUP->>SUP: create 0700 runtime directory and random credentials
    SUP->>MSF: spawn under PTY with credentials in the environment
    Note over SUP,MSF: A startup resource script loads msgrpc on 127.0.0.1
    MSF-->>SUP: console banner appears on the PTY
    SUP->>SUP: find the listening port and confirm the child process owns it
    SUP->>RPC: connect to the verified port
    RPC->>MSF: auth.login
    MSF-->>RPC: token
    RPC->>MSF: core.version
    MSF-->>RPC: version information
    Note over RPC,MSF: Credentials never appear on a command line
    UI->>SVC: show module details
    SVC->>RPC: get module info and options
    RPC->>MSF: module.info and module.options
    MSF-->>RPC: metadata
    RPC-->>SVC: typed module descriptor
    SVC-->>UI: descriptor for the form builder
    loop every few seconds
        RPC->>MSF: health check
    end
    UI->>SVC: quit
    SVC->>SUP: stop framework
    SUP->>MSF: SIGHUP, then SIGTERM, then SIGKILL after timeouts
```

**In plain language:** the application starts Metasploit itself, with a random one-time password that never appears in any process list. Before sending that password anywhere, it checks that the port really belongs to the Metasploit process it just started, so another local program cannot impersonate it. After login it asks Metasploit for module information, and it shuts everything down cleanly when you quit.

### 3.4 PTY console integration

```mermaid
flowchart LR
    KEY["Keyboard and paste"] --> TV["Terminal view<br/>key mapping"]
    TV -- "bytes" --> PM["PTY manager"]
    PM -- "write to master fd" --> PTY[("Kernel PTY pair")]
    PTY -- "stdin" --> MC["msfconsole"]
    MC -- "stdout and stderr" --> PTY
    PTY -- "read from master fd" --> SN["Socket notifier"]
    SN --> EMU["Terminal emulator<br/>screen buffer"]
    EMU --> PAINT["Painted grid<br/>with ANSI colours"]
    RES["Widget resized"] -- "TIOCSWINSZ" --> PTY
    PTY -. "SIGWINCH" .-> MC
```

**In plain language:** a PTY is a fake terminal provided by Linux. `msfconsole` believes it is talking to a real terminal, so colours, tab completion, paging and prompts behave as they do in any terminal. The window translates keystrokes into bytes, reads the output, interprets terminal escape codes into a grid of characters, and paints that grid. When you resize the window, the new size is passed to Linux so Metasploit can re-wrap its output.

### 3.5 Dynamic module configuration workflow

```mermaid
flowchart TD
    A["User selects a module"] --> B["Service asks the framework for module info"]
    B --> C["Service asks the framework for option definitions"]
    C --> D["Builder creates option descriptors<br/>type, required, default, choices, description"]
    D --> E{"Known option type?"}
    E -- yes --> F["Field registry picks widget and validator"]
    E -- no --> G["Fallback text field with warning marker"]
    F --> H["Form builder renders form<br/>required, optional, advanced"]
    G --> H
    H --> I["User edits values"]
    I --> J["Field validation while typing"]
    J --> K{"Payload, target or action changed?"}
    K -- yes --> L["Re-query dependent options and merge values"]
    L --> H
    K -- no --> M["User clicks Review"]
    M --> N["Cross-field validation and policy checks"]
    N --> O{"All checks pass?"}
    O -- no --> H
    O -- yes --> P["Configuration preview<br/>commands, datastore, redacted secrets"]
    P --> Q{"User confirms?"}
    Q -- no --> H
    Q -- yes --> R["Immutable execution request"]
    R --> S["Policy gate and audit entry"]
    S --> T["Integration layer calls the framework"]
```

**In plain language:** one generic engine builds every form. It asks Metasploit what the module needs, builds the right input boxes, checks what you type, and re-asks Metasploit if your choices change the available options (for example picking a different payload). You always see a preview before anything is sent. Until the policy gate exists (v0.6), the flow stops at the preview.

### 3.6 First-launch installation workflow

```mermaid
flowchart TD
    S["Start wizard"] --> C1["1 Detect distribution and architecture"]
    C1 --> C2["2 Check Python and Qt versions"]
    C2 --> C3["3 Look for msfconsole in known locations"]
    C3 --> F{"Found?"}
    F -- no --> M["Explain the problem<br/>show official install instructions<br/>offer manual path selection"]
    M --> R["Re-check"]
    R --> C3
    F -- yes --> C4["4 Validate path ownership and permissions"]
    C4 --> C5["5 Read framework version"]
    C5 --> C6["6 Check database status, read only"]
    C6 --> C7["7 Ask consent to start a managed framework instance"]
    C7 --> A{"Consent given?"}
    A -- no --> L["Limited mode, no live framework features"]
    A -- yes --> C8["8 Start framework with generated resource script"]
    C8 --> C9["9 Verify RPC connectivity"]
    C9 --> OK{"Healthy?"}
    OK -- yes --> D["10 Show dashboard"]
    OK -- no --> DIAG["Show diagnostics naming the exact failing check"]
    L --> D
```

**In plain language:** the wizard only looks, explains and asks. It never downloads or runs installers, never edits Metasploit's configuration, and never overwrites anything. If Metasploit is missing, it shows the official installation instructions and waits.

### 3.7 Security and permission boundaries

```mermaid
flowchart TB
    subgraph Z0["Zone 0 - kernel, root, package manager"]
        K["Linux kernel, apt, AppArmor"]
    end
    subgraph Z1["Zone 1 - operator account"]
        subgraph GUI["MSF Nexus GUI process"]
            APP["Application code"]
            POL["Policy gate and audit"]
        end
        subgraph FW["Metasploit process"]
            MSF["msfconsole and msgrpc"]
        end
        FILES[("XDG directories<br/>0700 and 0600")]
    end
    subgraph Z2["Zone 2 - other local users and processes"]
        OTHER["Other accounts"]
    end
    subgraph Z3["Zone 3 - untrusted network and targets"]
        TGT["Targets, banners, filenames, session output"]
    end

    APP -- "B1 loopback RPC and PTY" --> MSF
    OTHER -. "B2 loopback port and process list" .-> MSF
    OTHER -. "B2 blocked by file permissions" .-> FILES
    TGT -- "B3 untrusted data" --> MSF
    MSF -- "B3 sanitize before display" --> APP
    APP --> FILES
    K -. "B4 signed packages only" .-> APP
```

**In plain language:** four boundaries matter. B1 is the link between the GUI and Metasploit (same user, loopback only). B2 is protection against *other* users and programs (random port, random credential, nothing secret in the process list, strict file permissions). B3 is anything a target can influence, which is treated as hostile. B4 is the package channel, protected by apt signature verification. Programs running as the *same user* are in the same trust zone. The design cannot defend against them, and it says so ([THREAT_MODEL.md](docs/THREAT_MODEL.md)).

### 3.8 Debian packaging and update architecture

```mermaid
flowchart LR
    DEV["Developer"] -- "pull request" --> GH["GitHub repository"]
    GH --> CI["GitHub Actions"]
    CI --> T1["Tests, lint, type check, pip-audit, CodeQL"]
    CI --> T2["Build .deb in a clean container<br/>dpkg-buildpackage"]
    T2 --> T3["lintian"]
    T3 --> T4["Install tests in Debian, Ubuntu and Kali containers"]
    GH -- "version tag" --> REL["Release workflow"]
    REL --> ART["Package, SHA256SUMS, signature, SBOM"]
    ART --> GR["GitHub Releases"]
    ART -. "after v1.0" .-> APT["Signed APT repository"]
    GR --> U1["User runs apt install ./msf-nexus.deb"]
    APT --> U2["User runs apt update and upgrade"]
    U1 --> RUN["msf-nexus"]
    U2 --> RUN
    RUN -. "optional, off by default, notify only" .-> CHK["Update check"]
```

**In plain language:** every pull request is tested and a trial package is built and installed in clean Debian, Ubuntu and Kali containers. A version tag produces the release files. Updating is always done by `apt`. The application itself never installs anything. The optional update check only tells you a newer version exists.

### 3.9 Application startup and shutdown lifecycle

```mermaid
stateDiagram-v2
    [*] --> Launching
    Launching --> RootRefused: running as root
    RootRefused --> [*]
    Launching --> Preflight: normal user
    Preflight --> FirstLaunchWizard: no saved configuration
    Preflight --> FrameworkStarting: configuration found
    FirstLaunchWizard --> FrameworkStarting: wizard finished
    FirstLaunchWizard --> LimitedMode: user declines framework start
    FrameworkStarting --> Ready: RPC healthy
    FrameworkStarting --> Degraded: start failed or timed out
    Ready --> Degraded: health check fails
    Degraded --> FrameworkStarting: retry
    Ready --> ShuttingDown: user quits
    Degraded --> ShuttingDown: user quits
    LimitedMode --> ShuttingDown: user quits
    ShuttingDown --> Stopped: child processes ended and audit flushed
    Stopped --> [*]
```

**In plain language:** the application is always in exactly one of these states, and the UI shows which. Starting Metasploit can take many seconds, so *FrameworkStarting* is a normal, visible state. On exit, child processes are ended with escalating signals and timeouts so no orphaned `ruby` processes remain.

### 3.10 Data flow between GUI, integration layer and framework

```mermaid
flowchart LR
    subgraph P["Presentation"]
        V["Views and forms"]
        M["Qt models"]
    end
    subgraph A["Application"]
        S["Services"]
        VAL["Validators"]
    end
    subgraph G["Security"]
        PG["Policy gate"]
        AU["Audit log"]
        RD["Redaction and sanitizers"]
    end
    subgraph I["Integration"]
        RC["RPC client"]
        PM["PTY manager"]
        PA["Parsers to domain models"]
    end
    FW["Metasploit Framework"]
    DB[("SQLite")]

    V -- "1 user intent" --> S
    S -- "2 validate" --> VAL
    S -- "3 active action request" --> PG
    PG -- "4 record" --> AU
    PG -- "5 allowed request" --> RC
    RC -- "6 RPC call" --> FW
    FW -- "7 raw reply" --> PA
    PA -- "8 typed domain objects" --> S
    S --> RD
    RD -- "9 safe text and models" --> M
    M --> V
    S <--> DB
    V -- "keystrokes" --> PM
    PM -- "to terminal" --> FW
    FW -- "terminal bytes" --> PM
```

**In plain language:** structured data takes the path 1 to 9: intent in, validated, gated, sent, parsed into typed objects, sanitised and shown. Terminal data takes a separate, direct path between the terminal view and the real console, which is why Console Mode sits outside the policy gate.

---

## 4. Decision: RPC versus PTY

### The problem

The brief proposes a hybrid: RPC for structured operations and PTY for a native console. That is the right idea, but a naive version has a flaw: **sessions and jobs live in the memory of the framework process that created them.** A PTY `msfconsole` and a separate `msfrpcd` would be two independent frameworks that only share the database. A session opened in the console would be invisible to the RPC-driven Sessions page.

### Options

| Option | How it works | Pros | Cons |
|---|---|---|---|
| **A. Attached RPC** *(recommended hypothesis)* | `msfconsole` runs under the PTY and loads the `msgrpc` plugin from a startup resource script. One process serves both. | One shared state. Real terminal. | RPC lifecycle is tied to the console process. A user can `unload msgrpc` or `exit` and break the link. |
| B. Managed `msfrpcd` plus RPC consoles | Run `msfrpcd` only. Build the console UI on `console.create`, `console.read`, `console.write`, `console.tabs`. | One shared state. Robust daemon. | Not a TTY: no real terminal semantics, polling, per-console output buffers are drained by reads. |
| C. Two processes | PTY `msfconsole` plus separate `msfrpcd`. | Simple to launch. | **Two states. Sessions and jobs diverge.** Rejected. |
| D. Hybrid of A and B | A by default, B as fallback behind the same interface. | Resilient. | Two code paths to test. |

### Decision

Adopt **Option D**: implement a `FrameworkBackend` interface with two implementations, **AttachedBackend (A)** as the default and **ManagedDaemonBackend (B)** as the fallback. The rest of the application never knows which is active.

Metasploit's MessagePack RPC (default port 55553 for `msfrpcd`, 55552 for the `msgrpc` plugin when loaded from the console) is preferred over the separate JSON-RPC web service for v1.0 because it needs no additional server process. JSON-RPC (bearer token, default port 8081) is re-evaluated in the spike because its token can come from an environment variable.

### Open questions that **spike S-001** must answer on a real machine

1. Can `msgrpc` be loaded non-interactively from a resource script, with the credential taken from the environment, listening only on `127.0.0.1`?
2. How is TLS configured for the plugin, and is it worth enabling on loopback?
3. Do console `jobs` and `sessions` and the RPC `job.list` and `session.list` show the same objects?
4. Where does output of an RPC-started module go when the console is attached?
5. What happens on `unload msgrpc`, console `exit`, `Ctrl-C` and a crash, and can the supervisor detect each?
6. Cold start time and memory on Kali and on a Rapid7 package install.
7. Can the listening port be reliably matched to the child process through `/proc`?
8. Do the RPC method names, argument shapes and option `type` values match the fixtures we plan to record?
9. Is there a framework-provided module metadata cache that makes initial listing fast without thousands of RPC calls?
10. Does the Rapid7 container image work in GitHub Actions for integration tests?

Until S-001 is complete, no integration code beyond the interface definitions is written.

### Execution output

RPC `module.execute` returns a job identifier. Module output is not streamed back to the caller. Existing client libraries obtain output by running the command through an RPC console object. When guarded execution arrives (v0.6) the plan is one dedicated hidden RPC console per run, streaming into the Jobs view. Typing commands into the visible PTY programmatically is rejected as fragile.

### Terminal widget

PySide6 has no terminal widget. A `TerminalView` interface isolates the choice:

- **Candidate 1 (default):** `pyte` screen emulation painted by a custom Qt widget. Pure Python, no browser engine. Estimated 2–3 weeks to reach acceptable quality (scrollback, selection, copy/paste, resize, alt-screen, wide characters).
- **Candidate 2:** `xterm.js` inside QtWebEngine. Mature terminal, but it adds a browser engine and a JavaScript supply chain to a security tool.

Spike S-002 decides using these criteria: correctness on `msfconsole` banner, tab completion, paging, resize; security surface; packaging impact; effort.

Terminal escape sequences from Metasploit or from targets are handled by an allow-list. The widget ignores sequences that read the clipboard, change window titles to arbitrary text, or emit hyperlinks. This is a security requirement ([THREAT_MODEL.md](docs/THREAT_MODEL.md) T-05).

---

## 5. Dynamic configuration engine

**Goal:** one reusable, metadata-driven engine. No per-module screens.

### Components (all in `services` and `domain`, with only the form widgets in `ui`)

| Component | Package | Role |
|---|---|---|
| `ModuleDescriptor` | `domain` | Immutable description: type, full name, description, authors, references, platforms, architectures, targets, actions, rank, disclosure date, check support. |
| `OptionDescriptor` | `domain` | Name, framework type string, required, advanced, default, description, allowed choices. |
| `FieldSpec` | `domain` | Derived: widget kind, validator, serializer, display hints. |
| `OptionTypeRegistry` | `services` | Maps framework option types to `FieldSpec`. Unknown types fall back to a text field with a warning. |
| `ConfigSession` | `services` | Current values, which values the user touched, validation state. |
| `Validator` pipeline | `services` | Field validation, cross-field validation, policy validation. |
| `FormBuilder` | `ui` | Turns descriptors and specs into Qt widgets: Required, Optional, Advanced groups, search, reset-to-default. |
| `ConfigPreview` | `services` | Renders the equivalent console commands and resource script, with secrets redacted. |
| `ExecutionRequest` | `domain` | Immutable validated snapshot passed to the policy gate. |

### Initial type-to-widget mapping (hypothesis)

The exact type strings come from `module.options` on the installed framework. S-001 records real fixtures. The registry must never crash on an unseen type.

| Framework option kind | Widget | Client-side validation |
|---|---|---|
| string, raw | Text field (multi-line optional) | Length limits, control-character rejection |
| bool | Toggle | — |
| integer | Integer field | Parse as integer |
| port | Port field | 1–65535 (the **default value** always comes from the framework) |
| address | IP address or hostname field | Syntax only |
| address range (for example `RHOSTS`) | Target field with syntax hints | Syntax subset. The framework remains authoritative |
| enum | Dropdown | Value must be in the choices supplied by the framework |
| path | File selector | Canonicalised path, existence check, restricted base directories |
| regexp | Text field | Must compile |
| unknown | Text field plus warning marker | Control-character rejection only |

### Rules

- **Never hardcode defaults.** The displayed default is whatever Metasploit reports. Provide "Reset to framework default".
- **Never hide a required option.** Advanced options are collapsed, not removed.
- **Options are a function of (module, target, action, payload).** When any of these change, re-query and merge. Preserve values the user already typed where the option still exists.
- **Required versus optional is visually distinct** and a required-but-empty field blocks the Review step.
- **Validation is layered.** Field level (type), cross-field (for example compatible payload), and policy (scope). The framework's own checks remain authoritative. There is **no** RPC "validate only" call, and `check` actively probes a target, so `check` is an active action behind the policy gate.
- **Evasion-category modules** are browsable as metadata only. No guided GUI workflow for them is planned.
- **Preview** shows the console-equivalent commands and the structured option set. Secret-looking options (names containing pass, secret, token, key and similar) are redacted by default.
- **Control characters and newlines are rejected** in any value that could ever be turned into console text or a resource script.

---

## 6. First-launch automation

The wizard is a list of independent, read-only **checks**. Each returns `status` (pass, warn, fail), `evidence` (what was observed) and `remediation` (human-readable next step). Checks never modify anything outside MSF Nexus's own XDG directories.

| # | Check | What it reads | Fail behaviour |
|---|---|---|---|
| 1 | Distribution | `/etc/os-release` | Warn if not Kali, Debian or Ubuntu LTS. Continue. |
| 2 | Architecture | `platform.machine()` | Warn if unsupported. |
| 3 | Runtime | Python and PySide6 versions | Fail below the minimum. |
| 4 | Locate Metasploit | Allow-listed locations in order: `/usr/bin/msfconsole`, `/opt/metasploit-framework/bin/msfconsole`, then a user-chosen path. Never searched through an attacker-influenced `PATH` first. | Show official installation guidance. Offer manual path selection. |
| 5 | Validate path | Resolve symlinks. Check ownership and that no component is group- or world-writable. | Warn and require explicit confirmation for user-chosen paths. |
| 6 | Version | Run the framework's version query with a fixed argument list, a timeout and a sanitised environment | Show raw error. |
| 7 | Database | Read-only status check (for example `msfdb status`) | Warn. The framework works without a database. Offer instructions only. |
| 8 | Consent | User confirms starting a managed instance | Limited mode. |
| 9 | Start and RPC | Backend start, credential handshake, `core.version` | Show diagnostics with the failing step. |
| 10 | Persist | Write MSF Nexus's own settings file (0600) | Fail with the path and error. |

**Hard rules**

- No silent downloads. No `curl | sh`. No running `msfinstall`, `msfupdate` or `msfdb init` for the user. Show the command and let the user run it.
- No modification of `~/.msf4`, `database.yml` or Metasploit configuration.
- Do not overwrite an existing installation.
- Installation guidance links to official sources only: Kali's package, Rapid7's documentation, and the Metasploit documentation.

---

## 7. Debian packaging and updates

### Package design

| Item | Decision |
|---|---|
| Source and binary package | `msf-nexus` |
| Architecture | `all` (pure Python). File name `msf-nexus_<version>-1_all.deb` |
| Build system | `debhelper-compat`, `dh-python`, `pybuild` |
| `Depends` | `python3 (>= 3.11)`, `python3-pyside6.qtcore`, `python3-pyside6.qtgui`, `python3-pyside6.qtwidgets`, `python3-msgpack`, and `python3-pyte` if adopted. Confirm each exists on every target in spike S-003. |
| `Recommends` | `metasploit-framework`. This resolves on Kali. It is silently skipped where no such package is available, so installation never fails on stock Debian or Ubuntu. |
| `Suggests` | `postgresql` |
| `Conflicts` / `Replaces` | None. MSF Nexus must not touch Kali's Metasploit packages. |
| Installed files | `/usr/bin/msf-nexus`, the Python package under the distro's Python path, `/usr/share/applications/msf-nexus.desktop`, icons, man page, `/usr/share/doc/msf-nexus/` with a DEP-5 `copyright` file |
| AppArmor | Profile `/etc/apparmor.d/usr.bin.msf-nexus`, shipped in **complain mode** first, confining the GUI process only |
| Maintainer scripts | None beyond what debhelper generates. No network access, no downloads, no changes to Metasploit. |

Why the Metasploit relationship is `Recommends`, not `Depends`: Kali and Rapid7 both name their package `metasploit-framework` but install in different places (`/usr/share/metasploit-framework` versus `/opt/metasploit-framework`), and stock Debian and Ubuntu archives do not carry it. A hard dependency would make the `.deb` uninstallable on stock Debian and Ubuntu.

### Build, test and release

1. Every pull request builds a trial `.deb` in a clean container, runs `lintian`, and installs it in Debian 13, Ubuntu 26.04 and Kali rolling containers, then runs `msf-nexus --version` and an offscreen smoke test.
2. A version tag triggers the release workflow: package, `SHA256SUMS`, detached signature, SBOM. Third-party GitHub Actions are pinned by commit SHA. The signing key is never stored in the repository.
3. After v1.0, a signed APT repository (`InRelease`, key kept offline or on a hardware token, documented rotation plan) is added so users get updates from `apt upgrade`.

### Update model

Updates come only from `apt` (or a manual `apt install ./new.deb`). The application never updates itself and never runs as root. An optional, **off-by-default** check may tell the user that a newer version exists. It sends no identifying data.

### Alternative if distro PySide6 proves unworkable

A self-contained build (virtual environment under `/opt/msf-nexus`) is the fallback. It is easier to support across distributions but makes MSF Nexus responsible for security updates of bundled libraries. This is decided by spike S-003 and an ADR.

---

## 8. Repository structure

Your proposed layout is sound. Changes are marked and explained.

```text
metasploit-gui/
├── src/msf_nexus/
│   ├── __init__.py
│   ├── __main__.py            # NEW: enables python -m msf_nexus
│   ├── main.py                # argument parsing, root guard, logging bootstrap
│   ├── app.py                 # QApplication and composition root
│   ├── core/                  # paths, logging, errors, settings plumbing
│   ├── domain/                # RENAMED from models/: pure dataclasses and rules
│   ├── integration/
│   │   ├── detection/         # framework locator, distro and architecture probes
│   │   ├── rpc/               # MessagePack client, method wrappers, fake server
│   │   ├── pty/               # PTY process and supervisor
│   │   └── backend.py         # FrameworkBackend protocol (A and B implementations)
│   ├── security/              # policy gate, scope, audit, secrets, sanitizers
│   ├── storage/               # RENAMED from database/: SQLite and migrations
│   ├── services/              # use cases
│   ├── ui/                    # main window, pages, forms, terminal, Qt models
│   └── resources/             # RENAMED from assets/: icons, styles
├── tests/
│   ├── unit/
│   ├── integration/           # needs a real framework, marked and opt-in
│   ├── security/
│   ├── ui/                    # NEW: pytest-qt tests
│   └── fixtures/rpc/          # NEW: recorded, version-tagged RPC responses
├── spikes/                    # NEW: throwaway experiments, never imported by the app
├── packaging/
│   ├── debian/
│   ├── apparmor/
│   └── desktop/               # NEW: .desktop file and icons
├── scripts/
├── docs/
│   ├── adr/                   # NEW: Architecture Decision Records
│   ├── PLANNING_REVIEW.md
│   ├── THREAT_MODEL.md
│   └── INITIAL_ISSUES.md
├── .github/
│   ├── workflows/
│   ├── ISSUE_TEMPLATE/
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── dependabot.yml
├── README.md
├── LICENSE                    # BSD 3-Clause, already in the repository
├── THIRD_PARTY_NOTICES.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
├── ROADMAP.md
├── ARCHITECTURE.md
├── AI_DEVELOPMENT_GUIDE.md
├── CHANGELOG.md
├── pyproject.toml
└── .gitignore
```

**Why the changes:** `models` is ambiguous (Qt models or data models?), so `domain` and `ui/models` are separate. `database` becomes `storage` because it holds our own SQLite only, and we never touch Metasploit's database directly. `spikes/` keeps experiments out of production paths. Fixtures make most tests independent of a Metasploit installation.

Folders that are not needed yet are not created. Each appears in the milestone that first uses it.

**What exists after TASK-001 (v0.1, Prototype):**

| Path | Contents |
|---|---|
| `main.py`, `__main__.py` | CLI (`--version`, `--allow-root`), root guard, umask 077, XDG directories, logging |
| `app.py` | Composition root: `QApplication`, dark theme, main window |
| `core/paths.py`, `core/logging_setup.py` | XDG paths (0700 dirs, 0600 files), rotating redacting log |
| `domain/system_info.py` | `SystemInfo` dataclass |
| `integration/detection/system_probe.py` | Reads `platform`, `/etc/os-release` and the PySide6 version. No subprocess, no network |
| `services/system_info.py` | Use case behind the Dashboard |
| `ui/` | Main window, sidebar, Dashboard, read-only Settings, placeholder pages, About dialog |
| `resources/dark.qss` | Dark stylesheet |

`tests/unit/test_layering.py` enforces the dependency rules in section 2, and `tests/security/test_forbidden_apis.py` forbids subprocess, network, `eval`/`exec`, `pickle` and `shell=True` in application code.

---

## 9. Concurrency model

- One Qt event loop on the main thread. **No blocking calls on it.**
- RPC calls run on a worker thread through a small queue (`QThread` plus a worker `QObject`). Results return by Qt signals.
- The PTY master file descriptor is non-blocking and observed with `QSocketNotifier` on the main thread, which needs no thread.
- Long operations are cancellable and show progress.
- Output volume is bounded: terminal scrollback cap, RPC response size cap, and list models fetched lazily.

## 10. Local data locations

| Purpose | Location | Mode |
|---|---|---|
| Settings and UI preferences | `$XDG_CONFIG_HOME/msf-nexus/` (default `~/.config/msf-nexus/`) | dirs 0700, files 0600 |
| Assessment data, SQLite | `$XDG_DATA_HOME/msf-nexus/` | 0700 / 0600 |
| Logs and audit log | `$XDG_STATE_HOME/msf-nexus/` | 0700 / 0600 |
| Per-launch runtime files (generated resource script) | `$XDG_RUNTIME_DIR/msf-nexus/` | 0700 / 0600, deleted at start-up completion |

MSF Nexus does **not** write to `~/.msf4` or to any Metasploit directory.

## 11. Status labels

Every feature in the README, roadmap and UI carries one of these labels. A feature is never described as working without the label **Stable**.

| Label | Meaning |
|---|---|
| **Planned** | Designed, not started |
| **Prototype** | Exists, incomplete, not safe to rely on |
| **Experimental** | Works in tests, limited testing, may change |
| **Stable** | Tested on all supported platforms |
