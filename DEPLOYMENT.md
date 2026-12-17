# Production deployment

## Live services

- Web app: https://smart-clinic-booking-system-delta.vercel.app
- Screen prototype index: https://smart-clinic-booking-system-delta.vercel.app/prototype
- FastAPI: https://api-production-916821cc.up.railway.app
- Health and database check: https://api-production-916821cc.up.railway.app/health
- Interactive API docs: https://api-production-916821cc.up.railway.app/docs

The React frontend is deployed directly from this local project to Vercel Hobby using the Vercel CLI. No Git provider or repository is connected. The API, one-minute background worker, and PostgreSQL database run as three services in one Railway Free project. The Postgres service uses a persistent volume on Railway's private network; the app does not expose a public database endpoint. API startup runs Alembic migrations and an idempotent synthetic-data seed. The worker runs `python -m app.worker` and processes expired offers and due reminders every 60 seconds.

The Railway API origin is configured in the Vercel production build. FastAPI CORS is limited to the production Vercel origin. Production secrets are set as Railway variables and are not included in the frontend bundle or repository. Demo passwords are not documented here or embedded in the frontend; share them with evaluators through a private channel only.

### Live checks completed 17 December 2026

- Public Vercel site loaded over HTTPS and returned HTTP 200.
- All six named demo identities signed in through the production browser UI and reached their role workspace.
- The prototype index rendered all 33 screens.
- The Railway API returned `{"status":"ok","database":"connected"}`. Authenticated doctor-directory access returned both seeded doctors.
- A browser CORS preflight from the Vercel origin returned the matching `Access-Control-Allow-Origin`.
- Railway reports the API and worker deployments as successful and running. The worker service runs the minute-cycle process.
- All six demo identities authenticated. Doctor profiles, patient histories, appointment joins, confirmation notifications, the sample waitlist entry, and administrator patient/report views returned matching team names. Patient history is explicitly synthetic and contains no real clinical information.
- The public prototype displays all six team members and their project responsibilities.
- Authenticated workspaces display a persistent synthetic-data indicator.

## Demo sign-in

Use the production website's login screen. Each role shortcut fills the synthetic demo account email; enter the shared demo password provided privately by the project owner.

| Role | Email |
|---|---|
| Patient — Mohamed Nasreldeen | `patient@harborclinic.example.com` |
| Patient — Adham Ahmed | `patient2@harborclinic.example.com` |
| Doctor — Ahmed Mohamed Nagay | `doctor@harborclinic.example.com` |
| Doctor — Mohamed Yasser | `doctor2@harborclinic.example.com` |
| Clinic Staff — Mohamed Ragab Ali | `staff@harborclinic.example.com` |
| Clinic Administrator — Alla Mohamed Ali | `admin@harborclinic.example.com` |

The shared password is not listed here or embedded in the site. The six names and project responsibilities appear in the public prototype's Project Team section. Sample patient history contains no real clinical details.

## Hosting and free-tier notes

Provider limits were checked on 16 December 2026. Railway Free has a $5 monthly usage allowance, three service slots, and a 0.5 GB persistent volume; this project uses all three slots (API, worker, PostgreSQL). Railway usage is metered, and the included allowance is not a guarantee that traffic will remain free. Check Railway's current [Free plan](https://docs.railway.com/pricing/free-plan) and [usage rates](https://docs.railway.com/pricing/plans), monitor consumption, and keep a backup before evaluation. The provider may suspend or sleep services when allowances are exhausted. Vercel Hobby is intended for personal, non-commercial projects; review its [current plan limits](https://vercel.com/docs/plans/hobby).

Railway private networking encrypts traffic over WireGuard. Postgres is reachable only from the project network. No third-party email or SMS delivery credentials are configured; notifications are stored in the app's persistent inbox.

## Local development

```sh
cp .env.example .env
# Set JWT_SECRET and DEMO_PASSWORD to private values.
docker compose up --build
```

Local entry points are frontend `http://localhost:15173`, API `http://localhost:18000`, and PostgreSQL host port `55432`. PostgreSQL uses the named `clinic_data` volume. `docker compose down` preserves database data; `docker compose down -v` removes it.

## Operational notes

- Vercel frontend deployments are uploaded from the local project through the CLI; they are not connected to GitHub auto-deploys.
- Railway Free is usage-limited. Check the Railway dashboard during use, especially memory, CPU, and outbound transfer.
- The seeded accounts are synthetic evaluation accounts. Change the shared demo password or disable demo seeding before using the site with real people.
- The app does not send external email or SMS. The notification adapter writes to the in-app inbox.
- Free-tier hosting and a successful health check do not establish the PM1 99% monthly availability objective or production medical-data suitability.
