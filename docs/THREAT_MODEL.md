# MSF Nexus Threat Model

> **Status: design-stage threat model (pre-alpha).** Controls listed here are **requirements for implementation**, not statements that they already exist. Each control is tracked by an issue and must be verified by a test before the corresponding feature is labelled Stable.

Method: asset and trust-boundary analysis with STRIDE-style categories (Spoofing, Tampering, Repudiation, Information disclosure, Denial of service, Elevation of privilege). Review this document at every milestone and whenever a new integration point is added.

## 1. Scope and assumptions

- MSF Nexus is a local desktop application running as a normal user on Kali, Debian or Ubuntu.
- It drives an existing Metasploit Framework, which it starts as a child process of the same user.
- The operator is trusted but fallible. The operator may make mistakes, and may be tricked by hostile data.
- Processes running as **the same user** are inside the trust boundary. The application cannot defend against malware already running as the operator, and does not claim to.
- The Metasploit Framework's own vulnerabilities are out of scope (report them to Rapid7), but MSF Nexus must not make them easier to exploit.

## 2. Assets

| ID | Asset | Why it matters |
|---|---|---|
| A1 | Live sessions (shells, Meterpreter) | Direct access to compromised systems |
| A2 | RPC credentials and tokens | Full control of the framework |
| A3 | Assessment data: scope, notes, evidence, findings, loot | Confidential client data |
| A4 | Audit log | Accountability and incident review |
| A5 | Operator's account and host integrity | The app must not weaken the OS |
| A6 | Framework configuration and database | Must not be altered without consent |
| A7 | Release and update channel | Compromise reaches every user |
| A8 | Scope definitions | Wrong scope means unauthorised action |

## 3. Actors

| ID | Actor | Capability assumed |
|---|---|---|
| X1 | Operator | Trusted, can err |
| X2 | Other local user | Unprivileged, can list processes, connect to loopback ports, try to read files |
| X3 | Malware as the same user | Can read the user's files and environment. **Out of scope for prevention.** |
| X4 | Hostile target or network party | Controls banners, hostnames, filenames, service responses and session output |
| X5 | Supply-chain attacker | Targets PyPI, GitHub Actions, the package, or the update channel |
| X6 | Careless contributor or AI assistant | Introduces insecure code unintentionally |

## 4. Trust boundaries and attack surfaces

| Boundary | Between | Surfaces |
|---|---|---|
| B1 | GUI process and Metasploit process (same user) | Loopback RPC port, PTY, environment of the child, startup resource script |
| B2 | The operator's session and other local users | Loopback port reachable by anyone, `/proc/<pid>/cmdline` and `environ`, file permissions |
| B3 | Framework and targets | Any text from targets that reaches the UI: banners, hostnames, filenames, session output, loot names, module descriptions |
| B4 | Application and the package or update channel | `.deb`, APT repository, release assets, CI pipeline |
| B5 | GUI and user-chosen files | File selector, import, export, report paths |

## 5. Threats and controls

| ID | Cat. | Threat | Controls (requirements) | Residual risk |
|---|---|---|---|---|
| T-01 | S, E | A local user connects to the RPC port, or reads the RPC password from the process list | Loopback only. Random port. Per-launch random credential (at least 256 bits). Credential in the child's environment and a 0600 runtime resource script, never on a command line. Credentials never stored on disk long-term. | Same-user malware can read the child's environment (X3, accepted) |
| T-02 | S | Another process binds the chosen port first and receives the credential | Before sending credentials, verify through `/proc` that the listening socket belongs to the spawned child. Abort and retry if not. | Small time-of-check to time-of-use window |
| T-03 | T | Command or option injection through option values reaching `console.write`, a resource script or a shell | Structured RPC arguments, not string concatenation. No `shell=True`, ever. Reject control characters and newlines in values used for console text. Fixed argument lists for every subprocess. Fuzz tests on validators. | Framework-side parsing bugs |
| T-04 | T | Path traversal or symlink attacks in file selectors, report export, loot or evidence import | Canonicalise with `Path.resolve`. Restrict to chosen base directories. `O_NOFOLLOW` and `O_EXCL` for temporary files. Sanitise filenames from the framework or targets. 0700 directories. | User deliberately choosing a sensitive path |
| T-05 | I, T | Terminal escape sequences or markup in target or module text trigger clipboard access, spoofed UI, or HTML rendering | Plain-text rendering everywhere outside the terminal. Strip control characters. Terminal widget uses an allow-list of escape sequences and ignores clipboard (OSC 52), arbitrary title setting and hyperlink sequences. | Rendering bugs in third-party emulators |
| T-06 | I | Secrets appear in logs, previews, reports or crash output | Central redaction filter. Request bodies not logged above debug and never with credentials. Option-name heuristics for secrets. Log files 0600. Tests assert absence. | Secrets in unusual option names |
| T-07 | R | Audit log altered or incomplete | Append-only file with hash chaining. Entries written **before** an active action, outcome appended after. 0600. Export for external archiving. | A same-user attacker can rewrite the file (anchoring needed for stronger guarantees) |
| T-08 | E | GUI runs as root, giving any bug full system impact | Refuse to start as root without an explicit override. Warn loudly with the override. No setuid files. | Operator overrides |
| T-09 | E | A future privileged helper becomes an escalation path | No helper in v1.0. If added later: separate narrow binary, polkit-authorised, fixed operations, no arbitrary arguments, its own threat model. | Not applicable until designed |
| T-10 | T | Malicious or tampered package or dependency | Pin and hash development dependencies. Prefer Debian-packaged runtime libraries. `pip-audit` and Dependabot. SBOM per release. Signed release assets. No custom maintainer scripts. `lintian`. | Compromise of an upstream distro package |
| T-11 | T, E | CI compromise, secret leakage, malicious pull request | `permissions: contents: read` by default. Third-party Actions pinned by commit SHA. No secrets exposed to forked pull requests. Release workflow behind a protected environment. Signing key outside the repository. Branch protection and required reviews. | Maintainer account compromise (enable 2FA and hardware keys) |
| T-12 | D | Huge output or huge module lists freeze the UI | Lazy models and pagination. Output size and scrollback caps. Work off the UI thread. Timeouts on every RPC call. | Slow host |
| T-13 | T | Unsafe deserialization of RPC replies | MessagePack only, with strict size limits and string decoding rules. No `pickle`, no `yaml.load`, no `eval`. | Library bugs |
| T-14 | I | Operator acts outside authorised scope by mistake | Policy gate: active assessment required, targets checked against declared scope, typed confirmation, audit entry. Unresolvable target syntax is blocked with an explanation, not allowed. | **Console Mode bypasses the gate.** Operators can still choose to act out of scope. |
| T-15 | I | Evidence and assessment data readable by others | 0700 and 0600 permissions. Documentation recommends full-disk encryption. Optional encryption at rest considered after v1.0. | Stolen unencrypted disk |
| T-16 | S | Fake update notice or release | Updates only through apt with signature verification. Optional update check is notify-only, HTTPS, no auto-install. | User ignores apt warnings |
| T-17 | S, E | `PATH` or lookup hijack runs a fake `msfconsole` | Locate the framework in allow-listed absolute paths first. Check ownership and writable bits of every path component. User-chosen paths need explicit confirmation. Sanitised child environment. | Root-owned location compromised |
| T-18 | E | Confinement gaps: AppArmor protects the GUI but cannot confine `msfconsole` | State this plainly. Confine the GUI process. Ship the profile in complain mode first. Consider a separate permissive profile for the child later. | Residual by design |
| T-19 | S | Rogue server when attaching to an external RPC endpoint (future feature) | Loopback default. Refuse plaintext off-loopback. Trust-on-first-use certificate pinning with a visible fingerprint. | User accepts a wrong fingerprint |
| T-20 | I | Metasploit's own database or configuration altered through the GUI | The GUI never edits `database.yml` or `~/.msf4`. It reads status only and prints instructions for the user to run themselves. | — |

## 6. Residual risks (accepted and documented)

1. **Console Mode is unrestricted.** It is the real `msfconsole`. Guardrails apply to GUI actions only.
2. **Same-user adversaries are out of scope.** Anything running as you can read your environment and files.
3. **The policy gate enforces declared scope, not true authorisation.** It prevents mistakes, not misuse.
4. **The Metasploit process is not AppArmor-confined.** It needs broad access to work.
5. **Loopback TCP is the only transport Metasploit offers.** Other local users can reach the port. Authentication, randomness and the ownership check are the compensating controls.
6. **Upstream trust.** MSF Nexus trusts distro packages and the Metasploit Framework it drives.

## 7. Security test plan

| Technique | What is tested | Tooling |
|---|---|---|
| SAST | Injection, unsafe subprocess use, weak randomness, hardcoded secrets | Ruff `S` rules, CodeQL, optionally Semgrep |
| SCA | Known vulnerable dependencies, licence issues | `pip-audit`, Dependabot, OSV scanner, SBOM review |
| Unit tests | Validators, sanitizers, path canonicalisation, scope matching, redaction | pytest |
| Property and fuzz tests | Option validators, escape-sequence filter, scope parser, resource-script generator | hypothesis |
| IPC validation | Credential not in `/proc/<pid>/cmdline`, listener ownership check, loopback-only bind, token handling, behaviour when the framework dies | pytest against a real framework in a container |
| Privilege-boundary tests | Refuses root, no setuid, file and directory modes, no writes outside XDG directories | pytest |
| Packaging tests | `lintian`, file modes inside the `.deb`, no maintainer-script network use | CI containers |
| AppArmor | Profile loads, complain-mode logs reviewed before enforcement | Manual plus CI log check |
| Regression tests for every security bug | Each fixed vulnerability gets a test | pytest |

## 8. Review triggers

Re-open this model when: a new integration point appears (JSON-RPC, remote RPC, a helper binary), the execution feature lands (v0.6), a new dependency is added, the packaging model changes, or a vulnerability is reported.
