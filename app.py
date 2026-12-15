from flask import Flask,render_template,request,g,session
from config import Config
from models import db
from auth import install_auth
from activity_icons import EMOJI_ICONS,RABBIT_ICONS
from profile_import import MAX_IMPORT_BYTES
from urllib.parse import urlsplit
from sqlalchemy import event
from modules import schema
from modules.admin import diagnostics
from modules.timer.routes import register as timer_routes
from dashboard_time import dashboard_zone
from modules.weekly.routes import bp as weekly
from modules.dots.routes import bp as dots
from modules.reminders.routes import bp as reminders
import os
import secrets

app = Flask(__name__)
app.config.from_object(Config)
app.config["MAX_CONTENT_LENGTH"] = MAX_IMPORT_BYTES + 64 * 1024
for key in ("SECRET_KEY", "JWT_SECRET_KEY"):
    if len((app.config[key] or "").encode()) < 32:
        raise RuntimeError(f"{key} must contain at least 32 bytes.")
base_url = urlsplit(app.config["BASE_URL"])
if not base_url.hostname or base_url.scheme not in {"http", "https"}:
    raise RuntimeError("Set BASE_URL to the app's public URL.")
if app.config["COOKIE_SECURE"] and base_url.scheme != "https":
    raise RuntimeError("Secure cookies require an HTTPS BASE_URL.")
if not app.config["COOKIE_SECURE"] and base_url.hostname not in {"localhost", "127.0.0.1", "::1"}:
    raise RuntimeError("Insecure cookies are supported only for local development.")
app.config.update(SESSION_COOKIE_SECURE=app.config["COOKIE_SECURE"], SESSION_COOKIE_SAMESITE="Lax")

db.init_app(app)
diagnostics.start(app)
install_auth(app)
diagnostics.install(app)
timer_routes(app)
for feature in (weekly,dots,reminders):
    app.register_blueprint(feature)
app.jinja_env.globals["new_entry_id"]=lambda:secrets.token_hex(16)

@app.cli.command("purge-consent")
def purge_consent():
    """Run daily to remove expired consent evidence in bounded transactions."""
    from auth import utcnow
    from modules.consent import purge
    now = utcnow()
    while True:
        with db.engine.begin() as connection:
            if not purge(connection, now):
                break


@app.get("/")
def home():
    return render_template("home.html")

@app.before_request
def module_context():
    if request.blueprint and request.blueprint.split(".")[0] in ("weekly","dots","reminders"):
        g.uid=g.user_id
        saved=session.get("browser_zone",{})
        if "tz" in request.args or "offset" in request.args:
            g.zone,label,session["browser_zone"]=dashboard_zone(request.args.get("tz"),request.args.get("offset",0,type=int))
        else:
            g.zone,label,_=dashboard_zone(saved.get("tz"),saved.get("offset",0))
        g.user={"zone":label}
        db.session.remove()


app.jinja_env.globals.update(rabbit_icons=RABBIT_ICONS, emoji_icons=EMOJI_ICONS)


with app.app_context():
    if db.engine.dialect.name=="sqlite":
        @event.listens_for(db.engine,"connect")
        def configure_sqlite(conn,record):
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA busy_timeout=5000")
    schema.check_or_initialize(app)

if __name__=="__main__":
    if app.config["REMINDER_WORKER"]:
        from modules.reminders.delivery import start
        start(app)
    app.run(host="127.0.0.1",port=int(os.getenv("PORT","5250")))
