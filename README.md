# Happi Rabbit

One Flask application serves Time Tracker, Weekly Rabbit, RabbitDot and Rabbit Reminder. All four share one session and one database.

## Local development

Use Python 3.12 and Node 24. Install with `python -m pip install -r requirements.txt`, `npm ci` and `npm run build:neon-auth`. Use a private environment with separate random SECRET_KEY and JWT_SECRET_KEY values of at least 32 bytes each. Set BASE_URL to http://127.0.0.1:5250 and COOKIE_SECURE to 0 only on loopback. Use DATABASE_URL for an existing database with REQUIRE_EXISTING_DATABASE=1. Never initialize an existing database.

Run `python -B app.py`. Run the isolated platform checks with `python -B -m unittest discover -s tests -p test_platform.py`.

## Hosting

Railway builds the Dockerfile. Supply secrets through the host, use the public HTTPS BASE_URL, COOKIE_SECURE=1 and REQUIRE_EXISTING_DATABASE=1. Leave INITIALIZE_DATABASE disabled. Verify /health and existing records before accepting a deployment. See [providers](docs/external-services.md) and [authentication](docs/authentication.md).
# happirabbit
