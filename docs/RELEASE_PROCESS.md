# Release Process

> **Status: Planned.** This is the intended process. It will be exercised for the first time in M9 (Debian packaging) and revised from what is learned.

## Versioning

[Semantic Versioning](https://semver.org/). Pre-releases use `0.x`. The Debian package version is `<upstream>-1` (for example `1.0.0-1`).

## Release types

| Type | Example | Notes |
|---|---|---|
| Development snapshot | `0.3.0.dev1` | CI artifacts only, not announced |
| Pre-release | `0.8.0` | Marked pre-release on GitHub, for testers |
| Release candidate | `0.9.0` / `1.0.0-rc1` | Feature freeze, bug fixes only |
| Stable | `1.0.0` | Announced, all Must-tier acceptance criteria met |

## Checklist

**Before tagging**
- [ ] All milestone issues closed or explicitly deferred
- [ ] CI green on `main`
- [ ] `CHANGELOG.md` updated: version, date, Added/Changed/Fixed/Security
- [ ] Status labels audited: nothing marked Stable that did not pass its acceptance criteria
- [ ] Threat model reviewed (`docs/THREAT_MODEL.md`)
- [ ] `pip-audit` and dependency review clean, or findings documented
- [ ] Supported-platform matrix re-tested from clean containers
- [ ] Version bumped in one place and matches the Debian changelog

**Tagging and building**
1. Create a signed tag `vX.Y.Z` from `main`.
2. The release workflow builds the `.deb` in a clean container, runs `lintian`, installs it in the supported distributions and runs smoke tests.
3. The workflow produces: the package, `SHA256SUMS`, a detached signature, and an SBOM.
4. The signing key is **never** stored in the repository. Use a protected GitHub environment or sign locally on a trusted machine.

**After publishing**
- [ ] Download the published files and verify checksum and signature from a clean machine
- [ ] Install on at least one real Kali machine
- [ ] Publish release notes: what changed, known limitations, supported platforms, how to verify the download
- [ ] Open issues for anything found

## Security releases

Handled privately through GitHub security advisories, fixed on a private branch, released with an advisory and a CVE request where appropriate, and credited per `SECURITY.md`.

## APT repository (after v1.0)

Signed `InRelease` metadata, signing key kept offline or on a hardware token, documented key rotation and revocation process, repository documented in `docs/INSTALLATION.md`.

## Rollback

If a release is faulty: mark it as pre-release or delete the release assets, publish a fixed version with a higher number (never reuse a version), and note the problem in `CHANGELOG.md`.
