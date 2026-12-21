from unittest.mock import patch
import re
from support import (Case, app, db, User, TERMS_VERSION, PRIVACY_VERSION, PW,
                     diag, Activity, AdminGrant, Failure)
from html.parser import HTMLParser
from urllib.parse import urlparse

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


class Platform(Case):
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
            "/login": (["Happi Rabbit", "Organize your life.", "Make room for love.", "Email", "Password", "Sign in", "Continue with Google",
                        "Create an account", "Forgot password?",
                        "“Teach us to number our days, that we may gain a heart of wisdom.”", "— Psalm 90:12",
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
        links = [("Rabbit Insights", "/insights/"), ("Time Tracker", "/timer"), ("Weekly Rabbit", "/weekly/"),
                 ("RabbitDot", "/dots/"), ("Rabbit Reminder", "/reminders/"), ("RabbitFood", "/food/"), ("Forgetful Rabbit", "/forgetful/"), ("Gym Rabbit", "/gym/")]
        for path in ["/"] + [url for _, url in links]:
            with self.subTest(path=path):
                html = self.client.get(path).get_data(as_text=True)
                rails = re.findall(r'<aside[^>]*aria-label="Rabbit apps"[^>]*>.*?</aside>',html,re.S)
                self.assertEqual(len(rails), 1)
                self.assertNotIn("popover", rails[0])
                self.assertFalse(re.search(r'<button[^>]*(?:popovertarget="hr-drawer"|aria-label="Open app menu")', html))
                actual = Interface(rails[0]).links
                self.assertEqual(actual.index(("Rabbit Insights","/insights/")),
                                 actual.index(("Gym Rabbit","/gym/"))+1)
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

    def test_dot_recency_and_undo(self):
        from datetime import datetime, timedelta
        self.register("dot-labels@example.invalid")
        self.post("/dots/dots", action="create", name="Coffee", color="#99e1c6")
        path = "/dots/"
        def submit(action):
            return self.client.post(path, data=self.rendered_fields(path, action))
        self.assertIn("<small>Never logged</small>", self.client.get(path).text)
        with patch("modules.dots.routes.datetime") as clock:
            for days, text in [(14, "2 weeks ago"), (7, "1 week ago"), (3, "3 days ago"), (1, "yesterday")]:
                clock.now.side_effect = lambda zone: datetime.now(zone) - timedelta(days=days)
                self.assertEqual(submit("log").status_code, 303)
                clock.now.side_effect = lambda zone: datetime.now(zone)
                self.assertIn(f"<small>Last: {text}</small>", self.client.get(path).text)
        self.assertEqual(submit("log").status_code, 303)
        self.assertEqual(submit("undo").status_code, 303)
        self.assertIn("<small>Last: yesterday</small>", self.client.get(path).text)
        for count in (1, 2, 3):
            self.assertEqual(submit("log").status_code, 303)
        self.assertIn("<small>Today: 3 times</small>", self.client.get(path).text)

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
        self.assertIn(b"Coffee, Never logged", self.client.get("/dots/").data)
        for _ in range(2):
            self.assertEqual(self.client.post("/dots/", data=tap).status_code, 303)
        self.assertIn(b"Coffee, Today: 1 time", self.client.get("/dots/").data)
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
