# Happi Rabbit

One account connects seven tools for tracking time, following weekly goals, counting recurring events and remembering upcoming tasks, logging food, finding saved items and tracking workouts. Use the sidebar to switch tools without signing in again.

| Tool | Typical use | Where to look |
| --- | --- | --- |
| Time Tracker | Start a stopwatch or countdown for an activity and review time by day | Timer, Weekly Journal, Activities |
| Weekly Rabbit | Set a Monday–Sunday goal, schedule days and log progress early | Dashboard, Goals, Journal, Accomplishments |
| RabbitDot | Tap once per occurrence and review frequency over time | Dashboard, Dots, Journal, Patterns |
| Rabbit Reminder | Schedule a reminder, snooze it or mark it done | Dashboard, Reminders, Journal |
| Gym Rabbit | Log sets, reps, weight, minutes or miles and review personal records | Dashboard, Exercises, Journal, Progress |
| Forgetful Rabbit | Search saved links, numbers, addresses, notes and prompts | Dashboard, Saved, Archive |
| RabbitFood | Tap a food or drink to log nutrition, liters and price | Dashboard, Foods, Journal, Patterns |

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

Create a private `.env` file. Generate two independent keys by running `python -c "import secrets; print(secrets.token_hex(48))"` twice. Generate a third key for consent with `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. Replace all placeholders before starting. See [recovery and monitoring](docs/operations.md) before upgrading existing storage.

```dotenv
BASE_URL=http://127.0.0.1:5250
PORT=5250
COOKIE_SECURE=0
SECRET_KEY=<first-generated-key>
JWT_SECRET_KEY=<second-generated-key>
CONSENT_ENCRYPTION_KEY=<separate-Fernet-key>
ENABLE_EMAIL=0
NEON_AUTH_LINKING=0
REMINDER_WORKER=0
```

Use the writable local PostgreSQL restore for development. Set DATABASE_URL explicitly. Only run the following for an authorized empty disposable PostgreSQL database.

```sh
python -B -c "import os; os.environ.update(INITIALIZE_DATABASE='1', REQUIRE_EXISTING_DATABASE='0'); import app"
```

### Automatic table setup

On the configured Windows machine run `powershell -NoProfile -ExecutionPolicy RemoteSigned -File .\start-local.ps1` from the repository root. Stop the previous server first. The launcher uses the encrypted local setup credential only for the setup process, then starts the normal app on port 5250 with the restricted account. Setup targets only the restored happirabbit_local database on loopback.

For owner-authorized PostgreSQL deployments set `AUTO_CREATE_TABLES=1`, `REQUIRE_EXISTING_DATABASE=1` and `INITIALIZE_DATABASE=0` on the intended service. Verify a readable backup, database, search path and schema permissions first. The configured role needs permission to create tables and indexes and reference users. The default without opt-in is validation only. Never use the read-only snapshot connection for deployment.

Startup checks the baseline, then applies new numbered tables and indexes in one transaction before serving traffic. Concurrent workers serialize this step. The first authorized run adopts matching existing tables and records checksums in happi_table_versions. Without previous history, a completely absent feature cannot be distinguished from one never installed. Verify the expected feature inventory before first adoption. Missing baseline tables, partial installations, missing recorded tables and incompatible required columns stop startup. Investigate storage or restore from a verified backup before retrying. Never initialize an existing database to clear an error.

For existing storage, skip initialization and set DATABASE_URL, REQUIRE_EXISTING_DATABASE=1 and INITIALIZE_DATABASE=0. Use an isolated development database. Never point local initialization or tests at production.

Run `python -B app.py` and open [the sign-in page](http://127.0.0.1:5250/login). The minimal setup leaves delivery and Google disabled. To test email registration, configure a verified sender, a development key and a private test inbox.

## Service configuration

| Settings | Purpose |
| --- | --- |
| DATABASE_URL | PostgreSQL connection with the correct database, schema and TLS settings. Production uses Neon. |
| ENABLE_USAGE_ANALYTICS | Off by default. Set to 1 and restart to resume routine activity collection. Errors and account security events remain enabled. |
| CONSENT_ENCRYPTION_KEY | Required per environment. Keep an independent protected copy for recovery. |
| SECRET_KEY, JWT_SECRET_KEY | Independent secrets for the application and signed tokens. Use distinct values in each environment. |
| BASE_URL, PORT, COOKIE_SECURE | Public origin, listening port and HTTPS cookie protection. Use secure cookies in production. |
| ENABLE_EMAIL, EMAIL_FROM, BREVO_API_KEY | Brevo verification, recovery and reminder delivery. Verify the sender and outbound IP permissions. |
| NEON_AUTH_LINKING, NEON_AUTH_BASE_URL | Google authentication through Neon Auth. Configure the provider to allow the deployed origin and redirects. |
| REMINDER_WORKER | Enable on every web worker that accepts reminder writes. Each schedules its local changes, reloads deadlines on startup and uses shared PostgreSQL row claims. Restart failed workers promptly. If an instance is removed without replacement, restart a survivor to rescan pending deadlines. Verify email delivery and retire duplicate schedulers first. |
| ADMIN_EMAIL | The verified designated account also needs an explicit database grant and must select administrator mode. |
| POLICY_OPERATOR, POLICY_CONTACT | Public operator name and monitored support address for terms and privacy requests. |

## Checks and deployment

Run `python -B -m unittest discover -s tests -p test_platform.py` for isolated platform checks. They use disposable PostgreSQL storage and simulated email. Verify live email and Google separately.

Railway watches GitHub main. Before pushing, verify the target database and existing records. Keep the existing database guard enabled and initialization disabled. Never commit credentials, private exports or database files.

The Dockerfile builds browser assets with Node and runs Gunicorn as an unprivileged user. Build locally with `docker build -t happirabbit .`. For a hosted instance, supply runtime settings through the host and forward HTTPS traffic to PORT. Check the deployed commit, startup logs and `/health`. Then verify sign-in, account isolation and expected records in each tool. A health response alone cannot confirm delivery or data completeness.

## Data and support

Export each module separately before replacing data. Review the import preview and keep downloaded files private. Account deletion affects all Happi Rabbit apps. For an error, record the support ID, approximate time and affected page. Never send passwords, tokens or private exports in a bug report.

- [Authentication checks](docs/authentication.md)
- [Providers, backups and rollback](docs/external-services.md)
- [Known issues and fixes](docs/error-solutions.md)

### Resource checks
The release suite runs browser request budgets and database regression tests. Measure the idle and active workload, plan limits, current monthly bill and projected incremental cost before adding infrastructure. Record unknowns explicitly.

New installations build the indexes in [006_resource_indexes.sql](migrations/006_resource_indexes.sql). For existing databases the owner must rehearse and apply this additive script separately with a verified backup and check query plans before scaling. Reverting application code leaves the indexes usable. No scheduled database polling is required when no deadlines exist.

See [release performance checks](docs/operations.md#release-performance-comparison) for the PostgreSQL workload, limits and GitHub Actions comparison.
