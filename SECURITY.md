# Security Policy

## Supported versions

Phoenix is currently pre-release software. Security fixes are applied only to
the latest commit on `main` until the first stable release.

## Reporting a vulnerability

Do not disclose vulnerabilities, credentials, customer data, or reproduction
details in a public issue.

Use GitHub's private vulnerability reporting or a private repository security
advisory when that option is available. Include:

- The affected component and commit
- Clear reproduction steps or a minimal proof of concept
- Expected and observed behavior
- The likely impact, especially any cross-tenant exposure
- A suggested mitigation, if known

The maintainers will acknowledge a valid report as soon as practical, assess
severity, prepare a fix, and coordinate disclosure with the reporter. Please do
not test against systems or data you do not own or have permission to use.

## Security-sensitive project rules

- Every tenant-owned read and write must enforce tenant isolation.
- Marketplace access and refresh tokens must remain encrypted at rest.
- Production deployments must supply a unique `DJANGO_SECRET_KEY` and disable
  debug mode.
- Secrets and local databases must never be committed.
- Failed external API requests must not incorrectly consume user credits.
