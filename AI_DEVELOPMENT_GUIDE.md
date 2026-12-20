# AI Development Guide

This guide is for **AI assistants** (Claude, ChatGPT, NVIDIA Nemotron and others) and for the **human maintainer** directing them. Its purpose is to let any assistant contribute without breaking the architecture, the security model or working code.

> The maintainer is not a professional programmer. Assistants must therefore explain decisions in plain language, work in small steps, and never assume the maintainer will catch a subtle mistake.

## 1. Read these first, in this order

1. `README.md`: what the project is, and its status labels.
2. `ARCHITECTURE.md`: layers, dependency rules, decisions, diagrams.
3. `docs/THREAT_MODEL.md` and `SECURITY.md`: what must stay true.
4. `ROADMAP.md`: what is in scope now.
5. The issue or task you were given.
6. Any file in `docs/adr/` that touches your area.

If your instructions conflict with these documents, **stop and tell the maintainer**. Do not silently pick one.

## 2. Non-negotiable rules

**Architecture**
- Respect the layering in `ARCHITECTURE.md` §2. `ui` never imports `integration` or `storage`. `domain` imports nothing from the project. `services` may use `QtCore` but never `QtWidgets`.
- Active actions (execute, check, generate payload, write to a session, stop, kill) go through `services` then `security.policy` then `integration`. Never add another route.
- Do not create new top-level folders, layers or abstractions without an ADR.

**Metasploit data**
- Never hardcode module lists, option names, defaults or ports. Obtain them from the framework. Never write "port 4444" as a default.
- Never invent Metasploit RPC method names or response shapes. Verify against recorded fixtures or a running framework. If you cannot verify, say so and mark the code `# UNVERIFIED` with an issue link.

**Security**
- No `shell=True`. No string-built commands. Every subprocess gets a fixed argument list, a timeout, and a sanitised environment.
- No credentials, tokens or keys in source, tests, logs, examples or commit messages. Never put a secret on a command line.
- Validate and canonicalise every path. Create temporary files securely.
- Treat anything from the framework, targets or sessions as untrusted text. Render as plain text. Strip control characters.
- No `eval`, `exec`, `pickle`, or unsafe YAML.
- No network access from the application unless an issue explicitly requires it.
- Do not add stealth, persistence or evasion features.

**Dependencies**
- Do not add a dependency without an ADR. Prefer the standard library and Debian-packaged libraries.
- Do not pin to or import versions you have not checked exist.

**Honesty**
- Never mark placeholder code as complete. Label **Placeholder**, **Prototype**, **Experimental** or **Stable** per `ARCHITECTURE.md` §11.
- Never claim a test passed unless you ran it or the maintainer showed you the output. If you cannot run code, say "not run" and provide the exact command.

**Working style**
- Prefer the smallest change that satisfies the task.
- Do not rewrite or reformat working files you were not asked to touch.
- Preserve existing names, structure and style.
- Show changes as targeted edits with file paths. Provide a whole file only when it is new or when the maintainer asks.
- One task, one branch, one pull request.

## 3. How to respond to a task

For every task, structure the answer like this:

1. **Objective:** one or two plain-language sentences.
2. **Files:** the exact paths you will create or change (and files you will deliberately not touch).
3. **Implementation:** the code, with the path of each file stated above it, and a short explanation of the important decisions.
4. **Dependencies:** anything this relies on, and anything that relies on it.
5. **Acceptance criteria:** how we know it is done.
6. **Tests:** the tests you wrote, including at least one failure-path test.
7. **How to run:** the exact commands.
8. **Expected result:** what the maintainer should see on success.
9. **Documentation:** what changed in docs, `CHANGELOG.md`, ADRs.
10. **Risks and unknowns:** anything unverified.

## 4. Task template for the maintainer

Copy this when asking an assistant for work:

```text
Read README.md, ARCHITECTURE.md, AI_DEVELOPMENT_GUIDE.md and docs/THREAT_MODEL.md.

Task: <one sentence>
Issue: #<number>
Milestone: <name>
Allowed to change: <files or folders>
Must not change: <files or folders>
Acceptance criteria:
- <criterion>
- <criterion>
Out of scope: <list>

Follow the response structure in AI_DEVELOPMENT_GUIDE.md section 3.
Show me each file with its path. Explain how to test.
```

## 5. Review checklist for AI-generated code

Run this before every merge, and ask a **different** assistant to run it as an independent review.

**Correctness**
- [ ] Does it do only what the issue asks?
- [ ] Do all tests pass, and does at least one test fail when the feature is broken?
- [ ] Are errors handled, not swallowed (`except: pass`)?

**Architecture**
- [ ] Layering respected (the layering test passes)?
- [ ] No duplicated logic that already exists elsewhere?
- [ ] No hidden global state?

**Security**
- [ ] No `shell=True`, string-built commands, or unchecked paths?
- [ ] No secrets in code, logs, or test data?
- [ ] Untrusted text rendered as plain text?
- [ ] Active actions go through the policy gate?

**Qt specifics**
- [ ] No blocking call on the GUI thread?
- [ ] No widget created or touched from a worker thread?
- [ ] PySide6 APIs only (not PyQt, not PySide2)?
- [ ] Signals and slots connected and disconnected properly?

**Quality**
- [ ] `ruff`, `mypy`, `pytest` pass?
- [ ] Type hints on public functions?
- [ ] Docs and changelog updated?
- [ ] Placeholders labelled?

## 6. Common failure modes of AI-generated code in this project

| Failure | What to do instead |
|---|---|
| Invents Metasploit RPC methods or option names | Verify against fixtures or a real framework. Mark unverified code. |
| Hardcodes defaults such as ports or payloads | Read them from the framework. |
| Uses `subprocess.run(cmd, shell=True)` or f-string commands | Argument list, no shell. |
| Passes the RPC password on a command line | Environment plus 0600 runtime file, per ARCHITECTURE §3.3. |
| Imports PyQt6 or PySide2 | PySide6 only. PyQt6 is GPL and would change the licence situation. |
| Blocks the GUI with a long call | Worker thread plus signals. |
| Touches widgets from a thread | Emit a signal to the GUI thread. |
| Renders target text as rich text or HTML | Plain text only. |
| Rewrites whole files for a small change | Targeted edits. |
| Adds a convenient dependency | ADR first. |
| Marks a stub as "done" | Label it a placeholder. |
| Claims tests pass without running them | Say "not run" and give the command. |
| Hallucinates Debian packaging fields or package names | Verify against the distro's package index and `lintian`. |
| Writes `localStorage`-style or global caches for secrets | Secrets are ephemeral, per the architecture. |

## 7. Working with several assistants

Different assistants have different strengths. Use them as a team, not a relay race.

- **Planner / architect:** drafts designs and ADRs. Must cite which repository documents it relied on.
- **Implementer:** writes code for exactly one issue.
- **Reviewer:** a *different* assistant from the implementer. It runs the checklist in §5 and tries to break the change.
- **Security reviewer:** reads the diff against `docs/THREAT_MODEL.md`.

Every hand-off between assistants includes: the issue link, the branch name, what changed, what is unverified, and the commands to reproduce the test results. Prefer a short note in the pull request description over long chat history. The repository is the shared memory, and chat history is not.

If a model's output contradicts the repository documents, the repository wins, unless the maintainer approves a change and an ADR records it.

## 8. Definition of done

A task is done only when:

1. Acceptance criteria are met and demonstrated.
2. Tests exist and pass locally and in CI.
3. Lint and type checks pass.
4. Documentation and `CHANGELOG.md` are updated.
5. No secrets or machine-specific paths were committed.
6. Status labels are honest.
7. A reviewer other than the author has looked at it.
8. The maintainer understands, in plain language, what changed.

## 9. When in doubt

Stop and ask. A clear question costs minutes. A wrong assumption in a security tool can cost far more.
