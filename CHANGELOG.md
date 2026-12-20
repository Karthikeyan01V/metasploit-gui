# Changelog

All notable changes to this project are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project intends to follow [Semantic Versioning](https://semver.org/) once releases begin.

## [Unreleased]

### Added
- Initial planning and architecture documentation: README, ARCHITECTURE (with ten Mermaid diagrams), ROADMAP, SECURITY, CONTRIBUTING, AI_DEVELOPMENT_GUIDE, threat model, planning review and initial issue list.
- Architecture Decision Records 0001 to 0004 (status: Proposed) and an ADR template.
- Spike plans S-001 (RPC and PTY feasibility), S-002 (terminal widget) and S-003 (Debian packaging dry run).
- Planned-status installation, development and release-process documents, and a step-by-step GitHub setup guide.
- Code of Conduct, pull request template and issue forms.
- `scripts/create_github_issues.py`: creates labels, milestones and issues from `docs/INITIAL_ISSUES.md` (dry run by default).
- `scripts/publish_docs_to_github.py`: publishes the documents through a branch and pull request, never overwriting existing files (dry run by default).
- `.gitignore` for Python, Debian packaging, editor files and secret-like files.

### Notes
- No application code exists yet. This project is **pre-alpha, planning stage**.
- The repository's existing `LICENSE` (BSD 3-Clause, copyright 2026 Karthikeyan V) is kept unchanged. The planning documents were written to be compatible with it.
