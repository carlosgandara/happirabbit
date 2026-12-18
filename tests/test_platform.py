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
            "/neon-account/signup": (["Create account with Google", "Create password",
                "I am 18 or older.", "I agree to the", "Terms of Service", "and acknowledge the",
                "Privacy Policy", "."] + notice + ["Create Account", "Continue with Google"],
                ["password"] + checks),
            "/neon-account/signin": (["Continue with Google", "Choose the Google account you used to register.",
                                      "Continue with Google", "Create account with Google"], []),
            "/accept-policies": (["Review our updated terms", "Please review and accept our terms to continue using Happi Rabbit.",
                "I confirm I am 18 or older.", "I agree to the", "Terms of Service", "and acknowledge the",
                "Privacy Policy", "."] + notice + ["Agree and continue", "Sign out"], checks),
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
        for detail in ("named controls", "The administrator can see", "30 days"):
            self.assertIn(detail, policy)

    def test_interface_direct_sidebar(self):
        self.register("sidebar@example.invalid")
        links = [("Time Tracker", "/timer"), ("Weekly Rabbit", "/weekly/"),
                 ("RabbitDot", "/dots/"), ("Rabbit Reminder", "/reminders/"), ("RabbitFood", "/food/"), ("Forgetful Rabbit", "/forgetful/"), ("Gym Rabbit", "/gym/")]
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


    def test_interface_review_submission(self):
        from models import PolicyAcceptance
        email="review@example.invalid"
        self.register(email)
        with app.app_context():
            uid=User.query.filter_by(email=email).one().id
            PolicyAcceptance.query.filter_by(user_id=uid).delete()
            db.session.commit()
        self.assertTrue(self.client.get("/timer").location.endswith("/accept-policies"))
        page=self.client.get("/accept-policies")
        self.assertEqual(page.status_code,200)
        self.assertEqual(page.data.count(b'href="/terms"'),1)
        self.assertEqual(page.data.count(b'href="/privacy"'),1)
        self.assertIn(b'/terms#disputes',page.data)
        self.assertNotIn(b'tracking-note',page.data)
        fields=dict(terms_version=TERMS_VERSION, privacy_version=PRIVACY_VERSION,
                    policy_agreed="1", age_confirmed="1")
        for key in fields:
            self.assertEqual(self.post("/accept-policies",**{**fields,key:""}).status_code,400)
        self.assertEqual(self.client.post("/accept-policies",data=fields).status_code,400)
        self.assertEqual(self.post("/accept-policies",**fields).status_code,303)
        self.assertEqual(self.client.get("/timer").status_code,200)
        self.post("/logout")
        self.assertEqual(self.client.get("/timer").status_code,303)

    def test_session_return(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from auth import utcnow
        from datetime import timedelta
        from models import LoginSession

        self.register("resume@example.invalid")
        self.assertIn("Tap an activity to start",self.client.get("/").text)
        self.assertIn('aria-label="Home"',self.client.get("/home").text)
        for path in ("/login","/neon-account/signin"):
            self.assertEqual(self.client.get(path).location,"/timer")
        with self.client.session_transaction() as state:
            csrf = state["csrf_token"]
        result = self.client.post("/start",json={"color":"blue"},headers={"X-CSRF-Token":csrf})
        self.assertEqual(result.status_code,200)
        with patch("auth.utcnow",return_value=utcnow()+timedelta(minutes=3)):
            self.assertTrue(self.client.get("/active-timer").json["active"])

        old = self.client.get_cookie("refresh_token").value
        sid = old.split(".")[0]
        browser = self.client.get_cookie("session").value
        def tab(refresh=old, same_browser=True):
            client=app.test_client()
            client.set_cookie("refresh_token",refresh)
            if same_browser:
                client.set_cookie("session",browser)
            return client

        with app.app_context():
            expires=db.session.get(LoginSession,sid).expires_at
        # Two requests from sleeping tabs, both without a usable access token.
        tabs=[tab(),tab()]
        start=Barrier(2)
        def resume(client):
            start.wait(timeout=5)
            return client.get("/active-timer")
        with patch("auth.time",return_value=104), ThreadPoolExecutor(2) as pool:
            responses=list(pool.map(resume,tabs))
        self.assertEqual([r.status_code for r in responses],[200,200])
        self.assertTrue(all(r.json["activity"]=="Work" for r in responses))
        successor=tabs[0].get_cookie("refresh_token").value
        self.assertNotEqual(successor,old)
        self.assertEqual(successor,tabs[1].get_cookie("refresh_token").value)
        with patch("auth.time",return_value=105):
            # Lost response across a window boundary, same cookies on retry.
            retry=tab()
            self.assertEqual(retry.get("/timer").status_code,200)
            self.assertEqual(retry.get_cookie("refresh_token").value,successor)
            self.assertEqual(tab(same_browser=False).get("/active-timer").status_code,401)
        with patch("auth.time",return_value=115):
            self.assertEqual(tab().get("/active-timer").status_code,401)
        with app.app_context():
            self.assertEqual(db.session.get(LoginSession,sid).expires_at,expires)

        # A reopened browser only has the persistent cookie.
        self.client=tab(successor,same_browser=False)
        page=self.client.get("/login",follow_redirects=True)
        self.assertEqual(page.request.path,"/timer")
        self.assertTrue(self.client.get("/active-timer").json["active"])
        self.assertEqual(self.client.get("/admin").status_code,403)
        self.assertEqual(self.post("/logout").status_code,303)
        for client in tabs:
            self.assertEqual(client.get("/active-timer").status_code,401)
            self.assertEqual(client.get("/timer").location,"/login")

    def test_session_expiry(self):
        from auth import utcnow
        from datetime import timedelta
        self.register("expired@example.invalid")
        with patch("auth.utcnow",return_value=utcnow()+timedelta(days=31)):
            self.assertEqual(self.client.get("/timer").location,"/login")
            self.assertEqual(self.client.get("/login").status_code,200)
            self.assertEqual(self.client.get("/active-timer").status_code,401)

    def test_google_timer_and_password(self):
        from models import NeonIdentity
        email = "linked-admin@example.invalid"
        issuer = "https://id.example.invalid"
        fields = dict(password=PW, terms_version=TERMS_VERSION, privacy_version=PRIVACY_VERSION,
                      age_confirmed="1", policy_agreed="1")
        def google(mode="signin", **data):
            with self.client.session_transaction() as state:
                csrf = state["csrf_token"]
            return self.client.post("/neon-account/"+mode,json=dict(token="fake",**data),
                                    headers={"X-CSRF-Token":csrf})
        with patch.dict(app.config, NEON_AUTH_LINKING=True, NEON_AUTH_BASE_URL=issuer), \
             patch.object(diag,"ADMIN",email), patch("auth.verified_neon_identity") as verify:
            verify.return_value=(issuer,"linked",email)
            for path in ("/login","/register"):
                self.assertIn('id="google-launch"',self.client.get(path).text)
                self.assertEqual(google().json["code"],"google_signup_available")
            self.assertEqual(google("signup").status_code,400)
            self.assertEqual(google("signup",**fields).json["location"],"/timer")
            self.assertIn("Tap an activity to start",self.client.get("/timer").text)
            with app.app_context():
                uid=User.query.filter_by(email=email).one().id
                db.session.add(AdminGrant(user_id=uid))
                db.session.commit()
            self.post("/logout")
            for path in ("/login","/register"):
                self.client.get(path)
                self.assertEqual(google().json["location"],"/timer")
                page=self.client.get("/timer")
                self.assertIn('class="color-grid',page.text)
                self.assertIn("Switch mode",page.text)
                self.assertEqual(self.client.get("/admin").status_code,403)
                self.post("/logout")
                self.assertEqual(self.client.get("/timer").status_code,303)
            self.client.get("/login")
            verify.return_value=(issuer,"different",email)
            self.assertEqual(google().status_code,403)
            verify.side_effect=OSError("simulated provider outage")
            self.assertEqual(google().status_code,401)
            fallback=self.client.get("/login?google=failed").text
            self.assertIn("Happi Rabbit password",fallback)
            self.assertIn("Forgot password?",fallback)
            self.assertEqual(self.post("/login",email=email,password="incorrect").status_code,401)
            verify.reset_mock()
            self.assertEqual(self.post("/login",email=email,password=PW).status_code,303)
            verify.assert_not_called()
            self.assertEqual(self.client.get("/choose").status_code,200)
            self.post("/logout")
            self.client.get("/forgot-password")
            with patch("auth.send_email") as send:
                self.post("/forgot-password",email=email)
                token=send.call_args.args[-1]
            self.assertIn(self.post("/reset-password?token="+token,password="SecondSample456!").status_code,(200,303))
            self.client.get("/login")
            verify.reset_mock()
            self.assertEqual(self.post("/login",email=email,password="SecondSample456!").status_code,303)
            verify.assert_not_called()
            self.assertEqual(self.client.get("/timer").location,"/choose")
            self.assertEqual(self.client.get("/choose").status_code,200)
            self.post("/choose",mode="user")
            self.assertIn('class="color-grid',self.client.get("/timer").text)
            with app.app_context():
                self.assertEqual(User.query.filter_by(email=email).one().id,uid)
                self.assertEqual(db.session.get(NeonIdentity,uid).subject,"linked")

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

    def test_retry_identity(self):
        from modules.reminders import delivery
        from urllib.error import HTTPError
        from io import BytesIO
        import json
        row=dict(id=1,owner=10,revision=3,due=12345,name="Test",email="test@example.invalid")
        with app.app_context(),patch.object(delivery,"urlopen") as mail:
            mail.return_value.__enter__.return_value.status=201
            delivery.send(row)
            delivery.send(row)
            delivery.send(dict(row,revision=4))
            keys=[json.loads(call.args[0].data)["headers"]["idempotencyKey"] for call in mail.call_args_list]
            self.assertEqual(keys[0],keys[1])
            self.assertNotEqual(keys[0],keys[2])
            mail.side_effect=HTTPError("",400,"",{},BytesIO(b'{"code":"duplicate_parameter"}'))
            delivery.send(row)
            mail.side_effect=HTTPError("",400,"",{},BytesIO(b'{"code":"invalid_parameter"}'))
            with self.assertRaises(HTTPError):
                delivery.send(row)

    def test_idle_scheduler(self):
        from threading import Event
        from modules.reminders import delivery

        class EndTest(Exception):
            pass

        waits = []
        def wait(delay):
            waits.append(delay)
            if len(waits)==2:
                raise EndTest
            delivery.wake(app)

        changed = Event()
        with patch.dict(app.extensions), patch.object(delivery,"Event",return_value=changed), \
             patch.object(changed,"wait",side_effect=wait), \
             patch.object(delivery,"Thread") as thread, \
             patch.object(delivery,"next_delay",side_effect=[None,3600]) as check, \
             patch.object(delivery,"poll") as poll:
            delivery.start(app)
            with self.assertRaises(EndTest):
                thread.call_args.kwargs["target"]()
            self.assertEqual(waits,[None,3600])
            self.assertEqual(check.call_count,2)
            poll.assert_not_called()

    def test_resource_limits(self):
        from sqlalchemy import event
        from threading import Event
        from datetime import datetime, UTC, timedelta
        from modules.reminders import delivery
        page = self.register("resource-check@example.invalid")
        token = re.search(b'name="event-page" content="([^"]+)',page.data)[1].decode()
        with self.client.session_transaction() as session:
            headers = {"X-CSRF-Token":session["csrf_token"]}

        def batch(events):
            return self.client.post("/interaction", json={"page":token,"events":events}, headers=headers)
        clicks = [{"action":"Button","seconds":2}]*10
        self.assertEqual(batch(clicks+[{}]).status_code,400)
        self.assertEqual(batch(clicks[:1]+[{"action":"private text"}]).status_code,400)
        queries = []
        def capture(conn, cursor, statement, params, ctx, many):
            queries.append(statement.lower())
        with app.app_context():
            engine = db.engine
        event.listen(engine,"before_cursor_execute",capture)
        try:
            self.assertEqual(batch(clicks).status_code,204)
            self.assertEqual(sum("insert into admin_activity" in q for q in queries),1)
            queries.clear()
            self.assertFalse(self.client.get("/active-timer").json["active"])
            self.assertEqual(sum("timer_sessions" in q or "countdowns" in q for q in queries),1)
        finally:
            event.remove(engine,"before_cursor_execute",capture)
        with app.app_context():
            self.assertEqual(Activity.query.filter_by(kind="click",action="Button").count(),10)
            uid = User.query.filter_by(email="resource-check@example.invalid").one().id
            from models import Countdown, Log
            from auth import utcnow
            end = utcnow()-timedelta(seconds=10)
            db.session.add(Countdown(owner_id=uid,token="c"*32,color="blue",activity="Read",
                                     start_time=end-timedelta(minutes=1),end_time=end))
            db.session.commit()
        for _ in range(2):
            self.assertFalse(self.client.get("/active-timer").json["active"])
        with app.app_context():
            self.assertEqual(Log.query.filter_by(owner_id=uid,activity="Read").one().duration,60)
            db.session.execute(db.text("INSERT INTO foods (owner,name,icon) VALUES (:owner,:name,'f')"),
                               [{"owner":uid,"name":f"Sample {i:02}"} for i in range(41)])
            db.session.commit()
        for path in ["/food/","/food/foods"]:
            first=self.client.get(path).text
            self.assertIn('href="?page=2"',first)
            self.assertNotIn("Sample 40",first)
            self.assertIn("Sample 40",self.client.get(path+"?page=2").text)

        changed = Event()
        due = (datetime.now(UTC)+timedelta(hours=1)).replace(second=0,microsecond=0)
        with patch.dict(app.extensions,reminder_wake=changed):
            self.assertEqual(self.post("/reminders/reminders",action="create",name="Wake",
                                      when=due.strftime("%Y-%m-%dT%H:%M"),cadence="never").status_code,303)
            self.assertTrue(changed.is_set())
        with app.app_context(), patch.object(delivery,"send") as send:
            self.assertGreater(delivery.next_delay(),0)
            with patch.object(delivery,"clock",return_value=int(due.timestamp()*1000)):
                self.assertEqual(delivery.next_delay(),0)
                from concurrent.futures import ThreadPoolExecutor
                from threading import Barrier
                start = Barrier(3)
                def compete(_):
                    with app.app_context():
                        start.wait(timeout=5)
                        return delivery.poll()
                with ThreadPoolExecutor(3) as pool:
                    self.assertEqual(sum(pool.map(compete,range(3))),1)
                self.assertEqual(delivery.poll(),0)
                send.assert_called_once()
                self.assertGreater(delivery.next_delay(),0)
        self.post("/reminders/",**self.rendered_fields("/reminders/","done"))
        with app.app_context():
            self.assertIsNone(delivery.next_delay())
        self.assertEqual(self.post("/profile/delete",current_password=PW,confirm_delete="1").status_code,303)

    def test_weekly_quick_actions(self):
        self.register("quick@example.invalid")
        path = "/weekly/"
        self.assertIn(b"Create a goal", self.client.get(path).data)
        create = self.rendered_fields(path, "create")
        self.assertEqual(self.client.post(path, data=dict(create, name="Gym", unit="visits", target=3)).status_code, 303)
        for amount in ("2", "1"):
            log = self.rendered_fields(path, "log")
            self.assertEqual(self.client.post(path, data=dict(log, amount=amount)).status_code, 303)
        undo = self.rendered_fields(path, "undo")
        self.assertEqual(self.client.post(path, data=undo).status_code, 303)
        self.assertIn(b"2 of 3 visits", self.client.get(path).data)
        self.assertIn(b"Tap an activity to start", self.client.get("/timer").data)
        for page in ("/timer", path, "/dots/", "/reminders/"):
            self.assertIn(b">Journal</a>", self.client.get(page).data)

    def test_food_fluids(self):
        self.register("water@example.invalid")
        path = "/food/"
        form = dict(self.rendered_fields(path+"foods", "create"), name="Water")
        for amount in ["-1", "0.0001"]:
            self.assertEqual(self.client.post(path+"foods", data=dict(form, fluid_ml=amount)).status_code, 400)
        self.assertEqual(self.client.post(path+"foods", data=dict(form, fluid_ml=".355")).status_code, 303)
        for total in [b"0.355 L", b"0.71 L"]:
            tap = self.rendered_fields(path, "log")
            self.assertEqual(self.client.post(path, data=tap).status_code, 303)
            self.assertIn(total, self.client.get(path+"journal").data)
        self.assertIn(b'value="0.355"', self.client.get("/food/foods").data)
        for page in ["journal", "patterns"]:
            self.assertIn(b"0.71 L", self.client.get(path + page).data)

    def test_food_journal_totals(self):
        self.register("meal@example.invalid")
        path = "/food/"
        form = self.rendered_fields(path+"foods", "create")
        self.client.post(path+"foods", data=dict(form, name="Meal", calories="320", protein="15", carbs="32", fat="8"))
        for _ in range(2):
            self.client.post(path, data=self.rendered_fields(path, "log"))
        weekly, daily = self.client.get(path+"journal").text.split("<h2>Daily totals</h2>")
        for period in (weekly, daily):
            for value in ("640", "30 g", "64 g", "16 g"):
                self.assertIn("<strong>"+value+"</strong>", period)

    def test_food_history(self):
        self.register("food@example.invalid")
        path = "/food/"
        self.assertIn(b"Add food", self.client.get(path+"foods").data)
        self.assertNotIn(b'food-new', self.client.get(path).data)
        create = self.rendered_fields(path+"foods", "create")
        coffee = dict(create, name="Coffee", calories="120", protein="2.5", price="5.50")
        self.assertEqual(self.client.post(path+"foods",data=dict(coffee,price="-1")).status_code,400)
        self.assertEqual(self.client.post(path+"foods",data=coffee).status_code,303)
        tap = self.rendered_fields(path, "log")
        self.assertEqual(self.client.post(path,data=dict(tap,csrf_token="bad")).status_code,400)
        for _ in range(2):
            self.assertEqual(self.client.post(path,data=tap).status_code,303)
        dashboard = self.client.get(path).data
        self.assertIn(b"Coffee logged",dashboard)
        self.assertEqual(dashboard.count(b'aria-label="Log Coffee"'),1)
        for duplicate in (b"food-entry", b"food-stats", b"food-new", b'value="create"'):
            self.assertNotIn(duplicate, dashboard)
        self.assertEqual(self.client.post(path,data=coffee).status_code,400)
        journal = self.client.get("/food/journal").data
        self.assertEqual(journal.count(b'class="food-entry"'),1)
        self.assertIn(b"$5.50",journal)
        edit = self.rendered_fields("/food/foods","edit")
        self.assertEqual(self.client.post("/food/foods",data=dict(edit,name="Coffee",price="0")).status_code,303)
        self.assertIn(b"$0.00",self.client.get(path).data)
        self.assertIn(b"$5.50",self.client.get("/food/patterns").data)
        second = self.rendered_fields(path, "log")
        self.client.post(path,data=second)
        undo = self.rendered_fields(path,"undo")
        self.assertEqual(self.client.post(path,data=undo).status_code,303)
        entry = self.rendered_fields(path+"journal","edit")
        when = re.search(r'name="when" required value="([^"]+)"',self.client.get(path+"journal").text)[1]
        self.assertEqual(self.client.post(path+"journal",data=dict(entry,quantity=2,price="3.25",when=when)).status_code,303)
        self.assertIn(b"$6.50",self.client.get("/food/journal").data)
        self.assertEqual(self.client.post("/food/foods",data=dict(self.rendered_fields("/food/foods","delete"),confirm="yes")).status_code,303)
        self.assertIn(b"$6.50",self.client.get("/food/journal").data)
        self.assertEqual(self.client.post(path+"journal",data=self.rendered_fields(path+"journal","delete")).status_code,303)
        self.assertNotIn(b"$6.50",self.client.get("/food/journal").data)

    def test_food_isolation(self):
        self.register("other-food@example.invalid")
        path = "/food/"
        self.client.post(path+"foods",data=dict(self.rendered_fields(path+"foods","create"),name="Toast"))
        tap = self.rendered_fields(path,"log")
        self.client.post(path,data=tap)
        self.assertNotIn(b"Spent",self.client.get(path).data)
        entry = self.rendered_fields(path+"journal","delete")
        self.client=app.test_client()
        self.register("separate-food@example.invalid")
        self.assertNotIn(b"Toast", self.client.get(path).data)
        for path,action in [("/food/",tap),("/food/journal",entry)]:
            self.assertEqual(self.post(path,**{k:v for k,v in action.items() if k!="csrf_token"}).status_code,404)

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
            inputs = self.rendered_fields(path, "create")
            self.assertEqual(self.client.post(path, data={**inputs, **data}).status_code, 303, path)
        tap = self.rendered_fields("/dots/", "log")
        missing = {k:v for k,v in tap.items() if k != "csrf_token"}
        for invalid in (missing, {**missing, "csrf_token":"wrong"}):
            self.assertEqual(self.client.post("/dots/", data=invalid).status_code, 400)
        self.assertIn(b"Coffee, 0 today", self.client.get("/dots/").data)
        for _ in range(2):
            self.assertEqual(self.client.post("/dots/", data=tap).status_code, 303)
        self.assertIn(b"Coffee, 1 today", self.client.get("/dots/").data)
        journal = self.client.get("/dots/journal").data
        self.assertEqual(journal.count(b'class="event"'), 1)
        self.assertIn("csrf_token", self.rendered_fields("/dots/journal", "add"))
        for base,label in [("/weekly",b"Read"),("/dots",b"Coffee"),("/reminders",b"Call")]:
            self.assertIn(label,self.client.get(base+"/").data)
            for tail in ("/report","/backup","/import"):
                self.assertEqual(self.client.get(base+tail).status_code,200,base+tail)
        progress = self.rendered_fields("/weekly/", "log")
        self.assertEqual(self.client.post("/weekly/", data={**progress, "amount":"2"}).status_code,303)
        self.assertIn(b"Read", self.client.get("/weekly/journal").data)
        done = self.rendered_fields("/reminders/", "done")
        self.assertEqual(self.client.post("/reminders/", data=done).status_code,303)
        self.assertIn(b"Call", self.client.get("/reminders/history").data)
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
