"""Run against a disposable local database only."""
import os,tempfile,secrets,unittest,re
from unittest.mock import patch
from pathlib import Path
from urllib.parse import urlparse
temp=tempfile.TemporaryDirectory()
os.environ.update(DATABASE_URL="sqlite:///"+(Path(temp.name)/"platform.db").as_posix(),
    INITIALIZE_DATABASE="1",REQUIRE_EXISTING_DATABASE="0",BASE_URL="http://127.0.0.1:5251",
    COOKIE_SECURE="0",SECRET_KEY=secrets.token_hex(40),JWT_SECRET_KEY=secrets.token_hex(40),
    ENABLE_EMAIL="1",EMAIL_FROM="robot@example.invalid",BREVO_API_KEY="dummy",REMINDER_WORKER="0",
    NEON_AUTH_LINKING="0")
from app import app,db
from auth import TERMS_VERSION,PRIVACY_VERSION
from models import User
from modules.admin import diagnostics as diag
from modules.admin.models import Activity,AdminGrant,Failure
diag.ADMIN="owner@example.invalid"
app.config.update(TESTING=True)
PW="TestSample123!"

@app.get("/_fixture_failure")
def fail_sample():
    raise ValueError("never-store-secret")

class Platform(unittest.TestCase):
    def setUp(self):
        self.client=app.test_client()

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

    def test_admin(self):
        page=self.register(diag.ADMIN,True)
        self.assertIn(b"Administrator",page.data)
        self.post("/choose",mode="user")
        self.assertEqual(self.client.get("/admin").status_code,403)
        self.assertEqual(self.client.get("/admin/live").status_code,403)
        self.post("/choose",mode="admin")
        page=self.client.get("/admin")
        self.assertEqual(page.status_code,200)
        token=re.search(b'name="event-page" content="([^"]+)',page.data)[1].decode()
        with self.client.session_transaction() as sess:
            headers={"X-CSRF-Token":sess["csrf_token"]}
        def pulse(label):
            return self.client.post("/interaction",json={"action":label,"seconds":10,"page":token},headers=headers)
        self.assertEqual(pulse("Done").status_code,204)
        self.assertEqual(pulse("never-store-secret").status_code,400)
        failure=self.client.get("/_fixture_failure?token=never-store-secret")
        self.assertEqual(failure.status_code,500)
        ref=failure.headers["X-Request-ID"]
        details=self.client.get("/admin?q="+ref)
        self.assertIn(b"fail_sample",details.data)
        self.assertNotIn(b"never-store-secret",details.data)
        with app.app_context():
            self.assertEqual(Activity.query.filter_by(kind="click",action="Done").one().seconds,10)
        self.assertEqual(self.client.get("/admin/live").status_code,200)
        self.post("/logout")
        self.assertEqual(self.client.get("/admin").status_code,303)

    def test_modules(self):
        page=self.register("test@example.invalid")
        self.assertNotIn(b"How would you like",page.data)
        self.assertEqual(self.client.get("/choose").status_code,403)
        self.assertEqual(self.client.get("/admin").status_code,403)
        for path in ("/","/timer","/dashboard","/settings","/profile","/weekly/","/weekly/week","/weekly/journal",
                     "/weekly/accomplishments","/dots/","/dots/dots","/dots/journal","/dots/patterns",
                     "/reminders/","/reminders/reminders","/reminders/history"):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code,200)
        from datetime import datetime,timedelta,UTC
        for path,data in [
            ("/weekly/week",dict(name="Read",unit="pages",target=20)),
            ("/dots/dots",dict(name="Coffee",color="#99e1c6")),
            ("/reminders/reminders",dict(name="Call",when=(datetime.now(UTC)+timedelta(days=2)).strftime("%Y-%m-%dT%H:%M"),cadence="daily"))]:
            html=self.client.get(path).get_data(as_text=True)
            form=next(f for f in re.findall(r'<form\b.*?</form>',html,re.S)
                      if 'name="action" value="create"' in f)
            inputs=dict(re.findall(r'<input type="hidden" name="(\w+)" value="([^"]*)"',form))
            self.assertIn("csrf_token",inputs)
            self.assertEqual(self.client.post(path,data=data).status_code,400)
            self.assertEqual(self.client.post(path,data={**inputs,**data}).status_code,303,path)
        for base,label in [("/weekly",b"Read"),("/dots",b"Coffee"),("/reminders",b"Call")]:
            self.assertIn(label,self.client.get(base+"/").data)
            for tail in ("/report","/backup","/import"):
                self.assertEqual(self.client.get(base+tail).status_code,200,base+tail)
        self.post("/logout")
        self.client.get("/login")
        self.post("/login",email="test@example.invalid",password=PW)
        self.assertIn(b"Coffee",self.client.get("/dots/").data)
        self.assertEqual(self.post("/profile/delete",current_password=PW,confirm_delete="1").status_code,303)
        with app.app_context():
            for table in ("goals","dots","reminders"):
                self.assertEqual(db.session.execute(db.text("SELECT COUNT(*) FROM "+table)).scalar(),0)

def tearDownModule():
    with app.app_context():
        db.session.remove()
        db.engine.dispose()
    temp.cleanup()
