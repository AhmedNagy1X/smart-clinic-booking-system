# Smart Clinic Booking System

A full-stack appointment and clinic-operations application for **CSE251 Software Engineering at Alamein International University**. It demonstrates role-based access for patients and clinic teams, appointment scheduling, and Smart Waitlist & Slot Recovery. Clinic records shown in the public demo are synthetic evaluation data; no real patient information is used.

## Live deployment

- **Application:** https://smart-clinic-booking-system-delta.vercel.app
- **Clickable prototype and Project Team:** https://smart-clinic-booking-system-delta.vercel.app/prototype
- **FastAPI service:** https://api-production-916821cc.up.railway.app
- **OpenAPI documentation:** https://api-production-916821cc.up.railway.app/docs
- **API health:** https://api-production-916821cc.up.railway.app/health

## Project team

| Team member | Project responsibility | Allocated functional scope |
|---|---|---|
| Alla Mohamed Ali | Product Owner | FR1–FR4, FR25: identity, registration, profiles, patient records, waitlist enrollment |
| Mohamed Ragab Ali | Scrum Master | FR5–FR8: doctor profiles, catalog, search, specialties |
| Ahmed Mohamed Nagay | Developer | FR9–FR12: doctor schedules, slot availability, schedule exceptions, clinic hours |
| Mohamed Yasser | Developer | FR13–FR16, FR26, FR28: booking, cancellation, rescheduling, outcomes, queue entries, offer responses |
| Mohamed Nasreldeen | Developer | FR17–FR20, FR27: confirmation and reminder delivery, preferences, recovered-slot offers |
| Adham Ahmed | Developer | FR21–FR24, FR29: account administration, clinic reporting, clinic information, audit, waitlist policy |

See [team contribution mapping](docs/team-contributions.md) for the relevant services, source directories, tests, and assigned GitHub branches. Branch and documentation assignments describe responsibility areas; commit authorship uses the repository owner's configured Git identity and does not claim individual historical authorship.

## Features

- Patient registration, authentication, profile management, session revocation, and role-based permissions.
- Patient medical-history privacy and doctor access checks tied to care relationships.
- Doctor directory, specialty filters, provider profiles, and administration.
- Recurring schedules, clinic hours, exceptions, and derived availability.
- Appointment booking with final slot checks, cancellation, rescheduling, and visit outcomes.
- Persistent in-app booking confirmations, reminders, cancellation messages, and notification preferences.
- FIFO Smart Waitlist with matching constraints, expiring offers, acceptance, decline, and final availability checks.
- Clinic administration, operational reports, and searchable audit history.
- A clickable screen index for SCR-01–SCR-32 and SCR-30A, built from the application routes.

## Technology

- React 18, TypeScript, Vite, and reusable responsive CSS components.
- Python 3.12, FastAPI, and Pydantic.
- PostgreSQL 16 for local development; SQLAlchemy 2 and Alembic for persistence and migrations.
- Docker Compose for the local multi-service stack.
- Pytest for backend/API tests; Vitest and React Testing Library for frontend tests; Playwright for browser tests.

The backend is a modular monolith with twelve PM1 service modules and explicit service contracts. The notification adapter writes to the persistent in-app inbox; external email and SMS transport are not configured.

## Local setup

### Prerequisites

- Docker Desktop with Docker Compose v2.
- Node.js 20 or newer and npm, for frontend development and frontend tests.
- Python 3.12, for running backend tests outside the containers.

### Configure and run

From the project root:

```sh
cp .env.example .env
```

Edit `.env` before use. Replace `POSTGRES_PASSWORD`, `JWT_SECRET`, and `DEMO_PASSWORD` with private local values. Keep `.env` out of source control. `.env.example` contains placeholders only.

Start PostgreSQL, apply migrations, and seed synthetic demo records:

```sh
docker compose up -d db
docker compose run --build --rm api alembic upgrade head
docker compose run --build --rm api python -m app.seed
```

Start the API, minute worker, and frontend:

```sh
docker compose up --build
```

Open the frontend at http://localhost:15173, API docs at http://localhost:18000/docs, and health check at http://localhost:18000/health. API startup also runs migrations and the idempotent demo seed. The PostgreSQL data lives in the `clinic_data` named volume. `docker compose down` preserves it; `docker compose down -v` deletes it.

The seed creates synthetic Patient, Doctor, Clinic Staff, and Clinic Administrator demo accounts. Their shared password comes from the local `DEMO_PASSWORD` setting. Do not use demo accounts for real patient information.

### Run tests

With the Compose stack running:

```sh
docker compose exec api python -m pytest
```

Frontend unit tests and production build:

```sh
cd frontend
npm ci
npm test
npm run build
```

For Playwright browser tests, install Chromium once and keep the local Compose frontend available at port 15173:

```sh
npx playwright install chromium
npm run test:e2e
```

To run backend tests on the host, create a Python 3.12 virtual environment, install `backend/requirements.txt`, then run `python -m pytest` from `backend/`.

## Architecture and project documentation

- [Architecture and service responsibilities](docs/architecture.md)
- [FR1–FR29 requirement traceability](docs/requirement-traceability.md)
- [SCR-01–SCR-32 and SCR-30A screen traceability](docs/screen-traceability.md)
- [Database schema](docs/database.md)
- [System diagrams](docs/diagrams.md)
- [Team contribution mapping](docs/team-contributions.md)
- [Deployment and operational notes](DEPLOYMENT.md)
- [Final acceptance report](docs/final-acceptance-report.md)
- [Contribution guide](CONTRIBUTING.md)

## Security and license

Never commit `.env`, provider secrets, production demo passwords, private keys, or database exports. Report suspected exposures to the project maintainer and rotate affected credentials. This repository does not include a `LICENSE` file because the team has not selected a license; reuse is not granted by this project README.
