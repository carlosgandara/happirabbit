"""Run against a disposable local database only."""
import os,tempfile,secrets,unittest,re
from unittest.mock import patch
from pathlib import Path
from html.parser import HTMLParser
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

class Interface(HTMLParser):
    """Compare customer-facing text and controls without recording tokens."""
    def __init__(self, html):
        super().__init__()
        self.words, self.fields, self.links = [], [], []
        self.feed(html)

    def handle_data(self, text):
        if text.strip():
            self.words.append(" ".join(text.split()))

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "input" and attrs.get("type") != "hidden":
            self.fields.append((attrs.get("name"), "required" in attrs))
        if tag == "a":
            self.links.append((attrs.get("aria-label"), attrs.get("href")))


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

    def test_interface_account_copy(self):
        from auth import render_form
        notice = ["U.S. users", "— The terms include individual arbitration and a class action waiver, "
                  "with a small claims exception and a", "30-day opt-out", "."]
        agreement = ["I agree to the Terms of Service and acknowledge the Privacy Policy.",
                     "Terms of Service", "Privacy Policy"]
        consent = notice + ["I confirm that I am 18 years of age or older."] + agreement
        checks = ["age_confirmed", "policy_agreed"]
        credentials = ["email", "password"]
        expected = {
            "/login": (["Sign in", "Email", "Password", "Sign in", "Continue with Google",
                        "Create an account", "Forgot password?", "Less chaos. More hops.",
                        "Terms of Service", "Privacy Policy"], credentials),
            "/register": (["Give me my time back.", "Register", "Email", "Password"] + consent +
                          ["Register", "Sign up with Google", "Sign in", "Forgot password?"], credentials + checks),
            "/neon-account/signup": (["Create account with Google"] + notice +
                ["Finish setting up your account", "Create a Happi Rabbit password",
                 "Choose a password for Happi Rabbit. You’ll use it to confirm changes like deleting your account.",
                 "I am 18 or older."] + agreement + ["Create Happi Rabbit Account", "Continue with Google"],
                ["password"] + checks),
            "/neon-account/signin": (["Continue with Google", "Choose the Google account you used to register.",
                                      "Continue with Google", "Create account with Google"], []),
            "/accept-policies": (["Review account terms"] + consent + ["Continue", "Sign out"], checks),
        }
        with patch.dict(app.config, NEON_AUTH_LINKING=True, NEON_AUTH_BASE_URL="https://id.example.invalid"):
            for path, (words, fields) in expected.items():
                with self.subTest(path=path):
                    if path == "/accept-policies":
                        with app.test_request_context(path):
                            page = Interface(render_form("Review account terms")[0])
                    else:
                        response = self.client.get(path)
                        self.assertEqual(response.status_code, 200)
                        page = Interface(response.get_data(as_text=True))
                    self.assertEqual(page.words, ["Happi Rabbit", "Happi Rabbit"] + words)
                    self.assertEqual(page.fields, [(field, True) for field in fields])
                    if path != "/neon-account/signin":
                        for href in ("/privacy", "/terms"):
                            self.assertIn((None, href), page.links)
        policy = self.client.get("/privacy").get_data(as_text=True)
        for detail in ("named controls", "administrator dashboard", "30 days"):
            self.assertIn(detail, policy)

    def test_interface_direct_sidebar(self):
        self.register("sidebar@example.invalid")
        links = [("Time Tracker", "/timer"), ("Weekly Rabbit", "/weekly/"),
                 ("RabbitDot", "/dots/"), ("Rabbit Reminder", "/reminders/")]
        for path in ["/"] + [url for _, url in links]:
            with self.subTest(path=path):
                html = self.client.get(path).get_data(as_text=True)
                rails = re.findall(r'<aside[^>]*aria-label="Rabbit apps"[^>]*>.*?</aside>',html,re.S)
                self.assertEqual(len(rails), 1)
                self.assertNotIn("popover", rails[0])
                self.assertFalse(re.search(r'<button[^>]*(?:popovertarget="hr-drawer"|aria-label="Open app menu")', html))
                actual = Interface(rails[0]).links
                for link in links:
                    self.assertEqual(actual.count(link), 1)

    def test_admin(self):
        page=self.register(diag.ADMIN,True)
        self.assertIn(b"Administrator",page.data)
        self.post("/choose",mode="user")
        self.assertEqual(self.client.get("/admin").status_code,403)
        self.assertEqual(self.client.get("/admin/live").status_code,403)
        self.assertEqual(self.client.get("/admin/consent").status_code,403)
        self.post("/choose",mode="admin")
        history=self.post("/admin/consent",email=diag.ADMIN)
        self.assertEqual(history.status_code,200)
        self.assertIn(b"127.0.0.1",history.data)
        self.assertIn(b"18+ confirmed",history.data)
        self.assertIn(b"no-store",history.headers["Cache-Control"].encode())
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

    def test_consent(self):
        from models import ConsentReceipt, PolicyAcceptance
        from modules.consent import client_ip, purge
        from datetime import datetime
        with app.test_request_context(headers={"X-Real-IP":"203.0.113.7"},
                                      environ_base={"REMOTE_ADDR":"127.0.0.1"}):
            with patch.dict(app.config, TRUST_EDGE_IP=False, BEHIND_RAILWAY=True):
                self.assertIsNone(client_ip())
            with patch.dict(app.config, TRUST_EDGE_IP=False, BEHIND_RAILWAY=False):
                self.assertEqual(client_ip(),"127.0.0.1")
            with patch.dict(app.config, TRUST_EDGE_IP=True):
                self.assertEqual(client_ip(),"203.0.113.7")
        with app.test_request_context(headers={"X-Real-IP":"1.2.3.4, 5.6.7.8"}), patch.dict(app.config, TRUST_EDGE_IP=True):
            self.assertIsNone(client_ip())
        email="evidence@example.invalid"
        self.register(email)
        self.assertEqual(self.client.get("/admin/consent").status_code,403)
        with app.app_context():
            first=ConsentReceipt.query.filter_by(email=email).one()
            self.assertEqual(first.method,"password")
            fingerprint=first.device
            self.assertEqual(len(fingerprint),64)
            PolicyAcceptance.query.filter_by(user_id=first.user_id).delete()
            db.session.commit()
        fields=dict(terms_version=TERMS_VERSION,privacy_version=PRIVACY_VERSION,policy_agreed="1")
        self.assertEqual(self.post("/accept-policies",**fields).status_code,400)
        self.assertEqual(self.post("/accept-policies",age_confirmed="1",**fields).status_code,303)
        with patch.dict(app.config,CONSENT_YEARS=4,CONSENT_DEVICE_YEARS=2), patch("auth.utcnow",return_value=datetime(2028,2,29)):
            result=app.test_cli_runner().invoke(args=["close-account",email],input="y\n")
            self.assertEqual(result.exit_code,0,result.output)
        self.client=app.test_client()
        self.register(email)
        with app.app_context():
            old=ConsentReceipt.query.filter_by(email=email,user_id=None)
            self.assertEqual(old.count(),2)
            review=old.filter_by(method="review").one()
            self.assertEqual(review.device,fingerprint)
            self.assertEqual(review.device_expires,datetime(2030,2,28))
            self.assertEqual(review.expires,datetime(2032,2,29))
            purge(db.session,datetime(2030,2,28))
            db.session.commit()
            self.assertIsNone(review.device)
            self.assertIsNone(review.ip)
            purge(db.session,datetime(2032,2,29))
            db.session.commit()
            self.assertEqual(old.count(),0)
            self.assertIsNotNone(ConsentReceipt.query.filter_by(email=email).one().device)

    def test_consent_google(self):
        from models import ConsentReceipt
        self.client.get("/register")
        with self.client.session_transaction() as session:
            csrf=session["csrf_token"]
        email="evidence-google@example.invalid"
        with patch.dict(app.config,NEON_AUTH_LINKING=True), patch("auth.neon_endpoint",return_value="https://example.invalid"), patch("auth.verified_neon_identity",return_value=("test","abc",email)):
            result=self.client.post("/neon-account/signup",headers={"X-CSRF-Token":csrf},
                json=dict(token="dummy",password=PW,terms_version=TERMS_VERSION,
                privacy_version=PRIVACY_VERSION,age_confirmed="1",policy_agreed="1"))
            self.assertEqual(result.status_code,200)
        with app.app_context():
            self.assertEqual(ConsentReceipt.query.filter_by(email=email).one().method,"Google")

    def test_commercial_policies(self):
        with patch.dict(app.config, POLICY_CONTACT="support@example.invalid"):
            for path,version in (("/terms",TERMS_VERSION),("/privacy",PRIVACY_VERSION)):
                page=self.client.get(path).get_data(as_text=True)
                for expected in (version,"Draft for review","happirabbit.com","Time Tracker",
                                 "Weekly Rabbit","RabbitDot","Rabbit Reminder","Delete Account"):
                    self.assertIn(expected,page)
            self.assertIn('id="disputes"',self.client.get("/terms").get_data(as_text=True))
            self.assertIn('id="requests"',self.client.get("/privacy").get_data(as_text=True))
            login=self.client.get("/login").get_data(as_text=True)
            self.assertIn('href="/terms"',login)
            self.assertIn('href="/privacy"',login)
            self.assertNotIn('tracking-note',login)
            from auth import policy_error
            self.assertTrue(policy_error(dict(terms_version="happi-3",privacy_version="happi-3",
                                                 age_confirmed="1",policy_agreed="1")))

    def test_privacy_retention(self):
        from datetime import timedelta
        with app.app_context():
            now=diag.utcnow()
            old=Activity(at=now-timedelta(days=31),kind="error",page="test",action="GET",reference="expired")
            recent=Activity(at=now-timedelta(days=29),kind="page",page="test",action="GET",reference="recent")
            db.session.add_all([old,recent])
            db.session.flush()
            db.session.add(Failure(event_id=old.id,category="test",location="test",release="test"))
            db.session.commit()
            with patch.object(diag.secrets,"randbelow",return_value=0):
                diag.save("page","test","GET")
            self.assertIsNone(Activity.query.filter_by(reference="expired").first())
            self.assertIsNotNone(Activity.query.filter_by(reference="recent").first())
            self.assertIsNone(Failure.query.filter_by(category="test").first())

    def test_privacy_contact_and_closure(self):
        with patch.dict(app.config,POLICY_CONTACT="support@example.org",POLICY_OPERATOR="CG Group"):
            for path in ("/privacy","/terms"):
                response=self.client.get(path)
                for value in (b"CG Group",b"happirabbit.com",b"mailto:support@example.org"):
                    self.assertIn(value,response.data)
        email="closure@example.invalid"
        self.register(email)
        self.client.get("/profile")
        with app.app_context():
            uid=User.query.filter_by(email=email).one().id
            self.assertTrue(Activity.query.filter_by(user_id=uid).count())
            others={u.id for u in User.query.all() if u.id!=uid}
        other=Platform()
        other.setUp()
        other.register("preserve@example.invalid")
        with app.app_context():
            others.add(User.query.filter_by(email="preserve@example.invalid").one().id)
        result=app.test_cli_runner().invoke(args=["close-account",email],input="y\n")
        self.assertEqual(result.exit_code,0,result.output)
        with app.app_context():
            self.assertEqual({u.id for u in User.query.all()},others)
            for table,key in (("login_sessions","user_id"),("policy_acceptances","user_id"),
                              ("admin_activity","user_id"),("color_maps","owner_id")):
                self.assertEqual(db.session.execute(db.text(
                    f"SELECT COUNT(*) FROM {table} WHERE {key}=:uid"),{"uid":uid}).scalar(),0)
        self.assertIn(self.client.get("/profile").status_code,(302,303))
        self.assertEqual(other.client.get("/profile").status_code,200)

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
