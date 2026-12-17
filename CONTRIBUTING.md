# Contributing

This repository is the CSE251 Smart Clinic Booking System project. Keep changes aligned with PM1 and the service boundaries in [the architecture guide](docs/architecture.md).

## Branches and changes

Use the responsibility branch allocated in [the team contribution map](docs/team-contributions.md), or create a short-lived branch using `feature/<short-description>` for other work. Keep each commit focused and descriptive. Branch names and responsibility maps do not imply who authored existing code; Git commits use the configured contributor identity.

Before opening a pull request:

1. Run `python -m pytest` from `backend/` or `docker compose exec api python -m pytest` with the stack running.
2. Run `npm ci`, `npm test`, and `npm run build` from `frontend/`.
3. Run `npm run test:e2e` for UI or routing changes with the local Compose app running.
4. For schema changes, add an Alembic revision and verify a fresh database migration.
5. Update the relevant requirement, screen, architecture, or team traceability documentation.

## Security and demo data

- Never commit environment files, production secrets, tokens, private keys, database dumps, or real patient information.
- `.env.example` is the only environment template intended for version control. Replace its placeholders locally in `.env`.
- Keep public demo records synthetic and clearly labelled; do not enter real medical or personal data.
- Run Gitleaks before pushing. Review findings without copying secret values into issue descriptions or commit messages.
- Do not add a third-party notification provider or hosted secret to source code.

## Pull requests

Explain the user-facing or PM1 change, list its service boundaries, and include the tests run. Link any related requirement IDs and screen IDs. Preserve database relationships and role permissions when updating seed data or migrations.

## License

No reuse license has been selected. Do not add a license without an explicit team decision.
