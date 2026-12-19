from unittest.mock import patch
import re
from support import (Case, app, db, User, TERMS_VERSION, PRIVACY_VERSION, PW,
                     diag, Activity, AdminGrant, Failure)


class Sessions(Case):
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
