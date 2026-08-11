# Contributing to Phoenix

Thank you for helping build Phoenix. The project is in early alpha, so focused,
well-tested changes are more valuable than broad rewrites.

## Before you start

- Search existing issues and pull requests for related work.
- Open an issue before a large feature or architecture change.
- Do not include customer data, credentials, generated databases, or secrets.
- Keep changes inside an existing domain boundary when possible.

## Development workflow

1. Fork the repository and create a short-lived branch from `main`.
2. Create a Python 3.12 virtual environment.
3. Install `requirements/base.txt`.
4. Copy `.env.example` to `.env` and use development-only values.
5. Run migrations and the test suite.
6. Add or update tests for every behavior change.
7. Open a pull request using the repository template.

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements/base.txt
cp .env.example .env
.venv/bin/python manage.py migrate
.venv/bin/python manage.py check
.venv/bin/python manage.py test
```

## Pull request expectations

- Explain the user problem and the chosen solution.
- Keep unrelated formatting or refactors out of the change.
- Include migrations when a model changes.
- Preserve tenant isolation for every tenant-owned query.
- Keep marketplace credentials encrypted at rest.
- Confirm failed AI calls do not consume credits.
- Update user-facing documentation when behavior changes.

Maintainers may ask for a smaller change when a pull request mixes independent
concerns. This keeps review and rollback safe.

## Issues and feedback

Use a bug report for reproducible defects and a feature request for a concrete
seller problem. Avoid sharing passwords, API keys, OAuth tokens, personal data,
or private store information in public issues.

Security vulnerabilities must follow [SECURITY.md](SECURITY.md), not the public
issue tracker.
