# ADR 0004: Mandatory policy gate for active actions, and an honest Console Mode

- **Status:** Proposed
- **Date:** 2026-12-20
- **Related:** threat model T-14, `ARCHITECTURE.md` section 2

## Context

The project requires authorisation checks, scope restrictions, confirmation and safe controls before any exploit execution or payload generation. The integrated console is the real `msfconsole`, which can do anything the framework can. Only the operator can know whether they are authorised.

## Options considered

1. Gate only in the UI layer.
2. One mandatory gate in the call path between `services` and `integration`.
3. Restrict the console as well.

## Decision

Option 2. All active actions (execute, check, payload generation, session write, job stop, session kill) pass through `security.policy`, which requires an active assessment, checks declared scope, requires explicit confirmation and writes an audit entry before the action runs. Execution is off by default and enabled per assessment. Console Mode stays unrestricted (restricting it would break compatibility), and the UI says so with a persistent notice. Target syntax the gate cannot resolve is blocked with an explanation.

## Consequences

- The gate prevents mistakes by honest operators. It does not prove authorisation and is not a boundary against a malicious operator.
- A test must prove there is no route from `ui` or `services` to an active action that avoids the gate.
- Features arrive only after the gate exists (v0.6).

## Security and licensing impact

Central security control. Review with every change to `security/policy`.

## Verification

Gate-bypass tests, scope property tests, audit-chain verification.

## Review trigger

A new kind of active action, or a change to Console Mode.
