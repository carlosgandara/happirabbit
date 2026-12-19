"""Shared application fixture used by direct test runs and unittest discovery."""
import atexit
import os
import secrets
import unittest
import re
from unittest.mock import patch
import isolated
from cryptography.fernet import Fernet

os.environ.update(ENABLE_USAGE_ANALYTICS="0", DATABASE_URL=isolated.url, AUTO_CREATE_TABLES="0",
    INITIALIZE_DATABASE="1", REQUIRE_EXISTING_DATABASE="0", BASE_URL="http://127.0.0.1:5251",
    COOKIE_SECURE="0", SECRET_KEY=secrets.token_hex(40), JWT_SECRET_KEY=secrets.token_hex(40),
    CONSENT_ENCRYPTION_KEY=Fernet.generate_key().decode(), NEON_AUTH_PREVIEW="0",
    ENABLE_EMAIL="1", EMAIL_FROM="robot@example.invalid", BREVO_API_KEY="dummy", REMINDER_WORKER="0",
    NEON_AUTH_LINKING="0", NEON_AUTH_BASE_URL="https://id.example.invalid")
from app import app, db
from auth import TERMS_VERSION, PRIVACY_VERSION
from models import User
from modules.admin import diagnostics as diag
from modules.admin.models import Activity, AdminGrant, Failure
from sqlalchemy import inspect
from sqlalchemy.engine import make_url

diag.ADMIN="owner@example.invalid"
app.config.update(TESTING=True)
PW="TestSample123!"

with app.app_context():
    engine = db.engine
    if engine.url != make_url(isolated.url):
        raise RuntimeError("Test fixture refused a non-disposable engine")
    atexit.register(engine.dispose)
    tables = [engine.dialect.identifier_preparer.quote(t)
              for t, _ in reversed(inspect(engine).get_sorted_table_and_fkc_names()) if t and t!="happi_table_versions"]


@app.get("/_fixture_failure")
def fail_sample():
    raise ValueError("never-store-secret")


class Case(unittest.TestCase):
    def setUp(self):
        with engine.begin() as conn:
            for table in tables:
                conn.exec_driver_sql("DELETE FROM "+table)
        self.client=app.test_client()
        self.email=self._testMethodName.replace("_","-")+"@example.invalid"

    def json_post(self, path, **fields):
        with self.client.session_transaction() as state:
            csrf=state["csrf_token"]
        return self.client.post(path,json=fields,headers={"X-CSRF-Token":csrf})

    def second_client(self, email, password=PW):
        client=app.test_client()
        client.get("/login")
        with client.session_transaction() as state:
            form=dict(email=email,password=password,csrf_token=state["csrf_token"])
        self.assertEqual(client.post("/login",data=form).status_code,303)
        client.get("/timer")
        return client

    def post(self,path,**fields):
        with self.client.session_transaction() as session:
            fields.setdefault("csrf_token",session["csrf_token"])
        return self.client.post(path,data=fields)

    def register(self,email,admin=False):
        self.client.get("/register")
        with patch("auth.send_email") as send:
            res=self.post("/register",email=email,password=PW,terms_version=TERMS_VERSION,
                          privacy_version=PRIVACY_VERSION,age_confirmed="1",policy_agreed="1")
            self.assertEqual(res.status_code,200)
            link="/verify-email?token="+send.call_args.args[-1]
        self.assertEqual(self.post(link).status_code,200)
        if admin:
            with app.app_context():
                db.session.add(AdminGrant(user_id=User.query.filter_by(email=email).one().id))
                db.session.commit()
        self.assertEqual(self.post("/login",email=email,password=PW).status_code,303)
        return self.client.get("/",follow_redirects=True)

    def rendered_fields(self, path, action):
        html = self.client.get(path).get_data(as_text=True)
        forms = re.findall(r'<form\b.*?</form>', html, re.S)
        for form in forms:
            fields = dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)"', form))
            day = re.search(r'<input name="day" type="date" value="([^"]+)"', form)
            if day:
                fields["day"] = day[1]
            if f'<button name="action" value="{action}"' in form:
                fields["action"] = action
            if fields.get("action") == action:
                return fields
        self.fail(f"Missing {action} form on {path}")
