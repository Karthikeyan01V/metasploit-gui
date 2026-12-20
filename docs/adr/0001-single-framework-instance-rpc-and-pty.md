# ADR 0001: One framework instance serving both console (PTY) and RPC

- **Status:** Proposed (pending spike S-001)
- **Date:** 2026-12-20
- **Deciders:** Maintainer
- **Related:** `ARCHITECTURE.md` section 4, `docs/spikes/SPIKES.md` S-001, threat model T-01, T-02

## Context

MSF Nexus needs a real `msfconsole` terminal and a structured API for module metadata, jobs and sessions. Sessions and jobs live in the memory of the framework process that created them. Running a PTY `msfconsole` next to a separate `msfrpcd` would create two frameworks whose sessions and jobs are invisible to each other. Metasploit's RPC is TCP-only (MessagePack on port 55553 for `msfrpcd`, 55552 for the `msgrpc` plugin loaded from the console, and a separate JSON-RPC web service on 8081). `msfrpcd` takes its password through `-P` on the command line.

## Options considered

1. **A. Attached RPC:** `msfconsole` under a PTY loads `msgrpc` from a startup resource script. One process.
2. **B. Managed `msfrpcd` plus RPC console objects:** no PTY, console built from `console.create/read/write/tabs`.
3. **C. Two processes:** PTY `msfconsole` plus `msfrpcd`. Rejected because state diverges.
4. **D. A as default with B as fallback** behind one `FrameworkBackend` interface.

## Decision (proposed)

Adopt **D**. The application depends only on a `FrameworkBackend` interface. `AttachedBackend` is the default. `ManagedDaemonBackend` is the fallback if S-001 shows A is unreliable.

Credentials for the local link are generated per launch (at least 256 bits), passed through the child's environment into a 0600 resource script in `$XDG_RUNTIME_DIR`, never on a command line, never persisted. Before any credential is sent, the supervisor verifies through `/proc` that the listening socket belongs to the spawned child.

## Consequences

- One shared state for console, jobs and sessions.
- Console lifetime and RPC lifetime are coupled in option A. The supervisor must detect `unload msgrpc`, `exit` and crashes.
- Two backends to maintain and test if the fallback is needed.
- Module execution output must come from a hidden RPC console, because `module.execute` returns a job id rather than output.

## Security and licensing impact

Adds trust boundaries B1 and B2. No new dependencies beyond `msgpack`.

## Verification

Spike S-001 must answer the ten questions in `ARCHITECTURE.md` section 4. Acceptance: the plugin loads non-interactively with credentials from the environment, binds only to loopback, console and RPC show the same jobs and sessions, and all failure modes are detectable.

## Review trigger

Any S-001 failure, a change in Metasploit's RPC architecture, or a decision to support remote frameworks.
