# Happi Rabbit

One account connects four tools for tracking time, following weekly goals, counting recurring events and remembering upcoming tasks. Use the sidebar to switch tools without signing in again.

| Tool | Typical use | Where to look |
| --- | --- | --- |
| Time Tracker | Start a stopwatch or countdown for an activity and review time by day | Timer, Weekly Journal, Activities |
| Weekly Rabbit | Set a Monday–Sunday goal, schedule days and log progress early | Dashboard, Goals, Journal, Accomplishments |
| RabbitDot | Tap once per occurrence and review frequency over time | Dashboard, Dots, Journal, Patterns |
| Rabbit Reminder | Schedule a reminder, snooze it or mark it done | Dashboard, Reminders, History |

For example, use a timer to measure a walk, a weekly goal to aim for four walks, a dot to count each outing and a reminder to schedule the next one. Each tool keeps its own records.

## Application structure

Happi Rabbit runs as one Flask application with a shared account, session and database.

| Path | Responsibility |
| --- | --- |
| `app.py`, `config.py` | Application setup, configuration and startup checks |
| `auth.py`, `models.py` | Registration, verification, sessions, recovery and versioned policy acceptance |
| `modules/timer`, `modules/weekly`, `modules/dots`, `modules/reminders` | Feature routes and business rules |
| `modules/admin` | Restricted activity dashboard, support IDs and error diagnostics |
| `modules/schema.py`, `modules/storage.py` | Storage validation and shared database access |
| `templates`, `static`, `frontend` | Pages, styles, illustrations and browser source |
| `tests`, `docs` | Isolated checks and operating instructions |

## Run locally

Use Python 3.12 and Node.js 24. From the repository root, create a virtual environment and activate it.

```sh
python -m venv .venv
source .venv/bin/activate
```

In Windows PowerShell use `.\.venv\Scripts\Activate.ps1` for activation. Install dependencies and build the Google sign-in bundle.

```sh
python -m pip install -r requirements.txt
npm ci
npm run build:neon-auth
```

Create a private `.env` file. Generate two independent keys by running `python -c "import secrets; print(secrets.token_hex(48))"` twice. Replace both placeholders before starting.

```dotenv
BASE_URL=http://127.0.0.1:5250
PORT=5250
COOKIE_SECURE=0
SECRET_KEY=<first-generated-key>
JWT_SECRET_KEY=<second-generated-key>
ENABLE_EMAIL=0
NEON_AUTH_LINKING=0
REMINDER_WORKER=0
```

For a **new disposable local database only**, leave DATABASE_URL unset and run this once. It creates happi-local.db in the project folder.

```sh
python -B -c "import os; os.environ.update(INITIALIZE_DATABASE='1', REQUIRE_EXISTING_DATABASE='0'); import app"
```

For existing storage, skip initialization and set DATABASE_URL, REQUIRE_EXISTING_DATABASE=1 and INITIALIZE_DATABASE=0. Use an isolated development database. Never point local initialization or tests at production.

Run `python -B app.py` and open [the sign-in page](http://127.0.0.1:5250/login). The minimal setup leaves delivery and Google disabled. To test email registration, configure a verified sender, a development key and a private test inbox.

## Service configuration

| Settings | Purpose |
| --- | --- |
| DATABASE_URL | PostgreSQL connection with the correct database, schema and TLS settings. Production uses Neon. |
| SECRET_KEY, JWT_SECRET_KEY | Independent secrets for the application and signed tokens. Use distinct values in each environment. |
| BASE_URL, PORT, COOKIE_SECURE | Public origin, listening port and HTTPS cookie protection. Use secure cookies in production. |
| ENABLE_EMAIL, EMAIL_FROM, BREVO_API_KEY | Brevo verification, recovery and reminder delivery. Verify the sender and outbound IP permissions. |
| NEON_AUTH_LINKING, NEON_AUTH_BASE_URL | Google authentication through Neon Auth. Configure the provider to allow the deployed origin and redirects. |
| REMINDER_WORKER | Enable on one process only after verifying email delivery and retiring any duplicate scheduler. |
| ADMIN_EMAIL | The verified designated account also needs an explicit database grant and must select administrator mode. |
| POLICY_OPERATOR, POLICY_CONTACT | Public operator name and monitored support address for terms and privacy requests. |

## Checks and deployment

Run `python -B -m unittest discover -s tests -p test_platform.py` for isolated platform checks. They use temporary SQLite storage and simulated email. Verify live email and Google separately.

Run `python scripts/production_audit.py` to check release readiness. Follow the [production safeguards](docs/releases.md) for staging, approval, migrations and recovery. Railway watches GitHub main. Before pushing, verify the target database and existing records. Keep the existing database guard enabled and initialization disabled. Never commit credentials, private exports or database files.

The Dockerfile builds browser assets with Node and runs Gunicorn as an unprivileged user. Build locally with `docker build -t happirabbit .`. For a hosted instance, supply runtime settings through the host and forward HTTPS traffic to PORT. Check the deployed commit, startup logs and `/health`. Then verify sign-in, account isolation and expected records in each tool. A health response alone cannot confirm delivery or data completeness.

## Data and support

Export each module separately before replacing data. Review the import preview and keep downloaded files private. Account deletion affects all four modules. For an error, record the support ID, approximate time and affected page. Never send passwords, tokens or private exports in a bug report.

- [Privacy requests and administrator access](docs/privacy-operations.md)
- [Authentication checks](docs/authentication.md)
- [Providers, backups and rollback](docs/external-services.md)
- [Known issues and fixes](docs/error-solutions.md)
