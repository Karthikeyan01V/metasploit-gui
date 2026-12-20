# Security Policy

MSF Nexus is a security tool, so its own security matters. Thank you for helping keep it safe.

> **Project status: pre-alpha, planning stage.** There is no released version yet. The controls described below are design requirements that are being implemented and tested. See [docs/THREAT_MODEL.md](docs/THREAT_MODEL.md).

## Reporting a vulnerability

**Please do not open a public issue for a security problem.**

Use GitHub's private reporting: go to the **Security** tab of this repository and choose **Report a vulnerability**.

> **Maintainer to-do before the repository goes public:** enable *Private vulnerability reporting* in Settings, then add a security contact address here if you want one. Do not publish a personal address you do not want to be contacted on.

Please include:

- What you found and why it matters.
- Steps to reproduce, the affected version or commit, and your platform.
- Any proof of concept, kept as small as possible.

### What to expect

| Step | Target |
|---|---|
| Acknowledgement | within 7 days |
| Initial assessment | within 14 days |
| Fix or mitigation plan | within 90 days for confirmed issues, sooner for severe ones |
| Credit | in the release notes unless you prefer to stay anonymous |

These are best-effort targets for a volunteer-run project, not guarantees.

## Supported versions

| Version | Supported |
|---|---|
| `main` branch (pre-1.0) | Yes, best effort |
| Tagged pre-releases | No |
| 1.x (after release) | Latest minor version |

## Scope

**In scope**

- Code in this repository.
- The Debian package, its maintainer scripts and its AppArmor profile.
- The build and release workflows.
- How MSF Nexus starts, talks to and stops Metasploit.

**Out of scope**

- Vulnerabilities in the Metasploit Framework itself. Report those to Rapid7 through their published process.
- Vulnerabilities in Qt, Python or other upstream components. Report them upstream. Tell us as well if MSF Nexus should change its usage.
- Findings that require the attacker to already control the operator's user account. This is documented as outside the trust boundary.
- Social engineering of maintainers.

## Intended use and project policy

MSF Nexus is designed for **authorised security testing, research and education**, in environments where you have explicit permission.

- The project will **not** add stealth, persistence, evasion or anti-forensics features.
- Execution features, when they arrive, will be behind explicit authorisation, scope and confirmation checks.
- The scope checks are **safety rails against mistakes**. They are not proof of authorisation, and they do not apply to Console Mode, which is the real `msfconsole`.
- You are responsible for complying with the law and with your engagement agreements.

## Security design summary

These are the principles the implementation must satisfy. Each maps to threats in the threat model.

- Runs as a normal user and refuses to run as root unless explicitly overridden.
- Local-first. No telemetry. No network connections by default. Update checks, if offered, are opt-in and notify-only.
- Metasploit RPC is bound to loopback only, on a random port, with a per-launch random credential. Credentials are never put on command lines, in logs, in configuration examples or in source control.
- All subprocesses are started with fixed argument lists. `shell=True` is not used.
- All paths are canonicalised and restricted. Temporary files are created securely.
- Data from targets, modules and sessions is treated as untrusted and rendered as plain text.
- Every active action goes through one policy gate and produces a tamper-evident audit entry.
- Local data is stored under XDG directories with owner-only permissions.
- Supply chain: pinned CI actions, dependency auditing, SBOMs, signed release artifacts, no custom maintainer scripts that touch the network.

## Known limitations

- Console Mode bypasses GUI guardrails by nature.
- Metasploit offers RPC over TCP only. Other local users can reach the loopback port. Authentication, randomisation and an ownership check reduce but do not eliminate this exposure.
- AppArmor confines the GUI process, but not `msfconsole`.
- The application cannot defend against malware running as the same user.

## Hardening advice for users

- Do not run MSF Nexus or Metasploit as root unless a specific task requires it.
- Use full-disk encryption on machines holding assessment data.
- Keep the system and Metasploit updated.
- Keep assessment data on a machine you control, and remove it when an engagement ends.
- Verify downloaded packages against the published `SHA256SUMS` and signature.
