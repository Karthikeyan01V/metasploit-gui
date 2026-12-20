## What does this change?

<!-- One or two plain-language sentences. -->

## Linked issue

Closes #

## Type

- [ ] Feature
- [ ] Bug fix
- [ ] Documentation
- [ ] Security
- [ ] Tests / CI / packaging

## Status label of anything new

- [ ] Stable  - [ ] Experimental  - [ ] Prototype  - [ ] Placeholder (clearly labelled in code and UI)

## How was it tested?

<!-- Exact commands and what you saw. Write "not run" if you could not run them. -->

```text

```

## Checklist

- [ ] Does one thing only
- [ ] Tests added or updated and passing locally
- [ ] `ruff check .`, `ruff format --check .`, `mypy src` and `pytest` pass
- [ ] No secrets, credentials, real hostnames, target addresses or client data
- [ ] No `shell=True`, no string-built commands, no unchecked paths
- [ ] No new dependency (or an ADR in `docs/adr/` explains it)
- [ ] Layering respected: `ui` does not import `integration` or `storage`
- [ ] Active actions go through the policy gate (if applicable)
- [ ] Documentation and `CHANGELOG.md` updated
- [ ] Threat model reviewed if a trust boundary or integration point changed
- [ ] Commits are signed off (`git commit -s`)
- [ ] If AI assisted: another assistant or person reviewed it using `AI_DEVELOPMENT_GUIDE.md` section 5

## Unverified or risky parts

<!-- Anything you could not verify, e.g. Metasploit RPC behaviour. -->
