from unittest.mock import patch
import re
from support import (Case, app, db, User, TERMS_VERSION, PRIVACY_VERSION, PW,
                     diag, Activity, AdminGrant, Failure)


class Authentication(Case):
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
        def check_returning_user():
            # Same assertions for both providers, including refresh after inactivity.
            from datetime import timedelta
            from auth import utcnow
            self.client.delete_cookie("access_token")
            with patch("auth.utcnow",return_value=utcnow()+timedelta(minutes=10)):
                page=self.client.get("/timer")
            self.assertEqual(page.status_code,200)
            self.assertIn("Switch mode",page.text)
            self.assertIn("Saved across providers",self.client.get("/weekly/").text)
            self.assertEqual(self.client.get("/admin").status_code,403)
            self.assertEqual(self.post("/choose",mode="admin").location,"/admin")
            self.assertEqual(self.client.get("/admin").status_code,200)
            self.assertEqual(self.post("/logout").location,"/login")
            self.assertEqual(self.client.get("/timer").location,"/login")
            self.assertEqual(self.client.get("/admin").location,"/login")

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
            goal=self.rendered_fields("/weekly/week","create")
            self.assertEqual(self.client.post("/weekly/week",data=dict(goal,
                name="Saved across providers",unit="visits",target=2)).status_code,303)
            self.post("/logout")
            for path in ("/login","/register"):
                self.client.get(path)
                self.assertEqual(google().json["location"],"/timer")
                page=self.client.get("/timer")
                self.assertIn('class="color-grid',page.text)
                self.assertIn("Switch mode",page.text)
                self.assertEqual(self.client.get("/admin").status_code,403)
                check_returning_user()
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
            response=self.post("/login",email=email,password=PW)
            self.assertEqual((response.status_code,response.location),(303,"/timer"))
            self.assertIn("Switch mode",self.client.get("/timer").text)
            self.assertEqual(self.client.get("/admin").status_code,403)
            verify.assert_not_called()
            self.assertEqual(self.client.get("/choose").status_code,200)
            check_returning_user()
            self.client.get("/forgot-password")
            with patch("auth.send_email") as send:
                self.post("/forgot-password",email=email)
                token=send.call_args.args[-1]
            self.assertIn(self.post("/reset-password?token="+token,password="SecondSample456!").status_code,(200,303))
            self.client.get("/login")
            verify.reset_mock()
            response=self.post("/login",email=email,password="SecondSample456!")
            self.assertEqual((response.status_code,response.location),(303,"/timer"))
            self.assertIn("Switch mode",self.client.get("/timer").text)
            self.assertEqual(self.client.get("/admin").status_code,403)
            verify.assert_not_called()
            self.assertEqual(self.client.get("/choose").status_code,200)
            self.post("/choose",mode="user")
            self.assertIn('class="color-grid',self.client.get("/timer").text)
            with app.app_context():
                self.assertEqual(User.query.filter_by(email=email).one().id,uid)
                self.assertEqual(db.session.get(NeonIdentity,uid).subject,"linked")
