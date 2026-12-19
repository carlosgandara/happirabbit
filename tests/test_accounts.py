"""Identity and ownership checks through real routes. No delivery or live accounts."""
from datetime import timedelta
from unittest.mock import patch
import auth
from support import Case, app, db, PW, User, TERMS_VERSION, PRIVACY_VERSION

NEW = "Another987!password"


class Accounts(Case):
    def signup(self, **changes):
        form=dict(email=self.email,password=PW,age_confirmed="1",policy_agreed="1",
                  terms_version=TERMS_VERSION,privacy_version=PRIVACY_VERSION)
        return self.post("/register",**{**form,**changes})

    def test_unverified_and_expired_links(self):
        self.client.get("/register")
        with patch("auth.send_email") as mail:
            self.assertEqual(self.signup(age_confirmed="").status_code,400)
            self.assertEqual(self.signup(privacy_version="old").status_code,400)
            mail.assert_not_called()
            self.assertEqual(self.signup().status_code,200)
            first=mail.call_args.args[-1]
            self.assertEqual(self.post("/login",email=self.email,password=PW).status_code,401)
            self.signup()
            second=mail.call_args.args[-1]
        self.assertNotEqual(first,second)
        self.assertEqual(self.post("/verify-email?token="+first).status_code,400)
        with patch("auth.utcnow",return_value=auth.utcnow()+timedelta(hours=2)):
            self.assertEqual(self.post("/verify-email?token="+second).status_code,400)
        self.assertEqual(self.post("/verify-email?token="+second).status_code,200)
        self.assertEqual(self.post("/verify-email?token="+second).status_code,400)

    def test_registration_cannot_replace_verified_password(self):
        self.register(self.email)
        self.post("/logout")
        self.client.get("/register")
        with patch("auth.send_email") as mail:
            self.assertEqual(self.signup(password=NEW).status_code,200)
            mail.assert_not_called()
        self.assertEqual(self.post("/login",email=self.email,password=NEW).status_code,401)
        self.assertEqual(self.post("/login",email=self.email,password=PW).status_code,303)

    def test_reset_purpose_expiration_reuse_and_revocation(self):
        self.register(self.email)
        other=self.second_client(self.email)
        with patch("auth.send_email") as mail:
            self.post("/forgot-password",email=self.email)
            token=mail.call_args.args[-1]
        self.assertEqual(self.post("/verify-email?token="+token).status_code,400)
        path="/reset-password?token="+token
        with patch("auth.utcnow",return_value=auth.utcnow()+timedelta(minutes=16)):
            self.assertEqual(self.post(path,password=NEW).status_code,400)
        self.assertIn(self.post(path,password=NEW).status_code,(200,303))
        self.client.get("/login")
        self.assertEqual(self.post(path,password=PW).status_code,400)
        self.assertEqual(other.get("/active-timer").status_code,401)
        self.assertEqual(self.post("/login",email=self.email,password=PW).status_code,401)
        self.assertEqual(self.post("/login",email=self.email,password=NEW).status_code,303)

    def test_password_change_requires_current_and_revokes_other_device(self):
        self.register(self.email)
        other=self.second_client(self.email)
        def change(old,repeat):
            return self.post("/profile/password",current_password=old,new_password=NEW,confirm_password=repeat)
        self.assertEqual(change("wrong",NEW).status_code,400)
        self.assertEqual(change(PW,"different").status_code,400)
        self.assertEqual(other.get("/timer").status_code,200)
        self.assertEqual(change(PW,NEW).status_code,303)
        self.assertEqual(other.get("/timer").location,"/login")
        self.assertEqual(self.client.get("/timer").status_code,200)

    def test_wrong_password_limit_and_recovery(self):
        self.register(self.email)
        self.post("/logout")
        self.client.get("/login")
        with patch("auth.time",return_value=9000):
            for _ in range(auth.ACCOUNT_FAILURE_LIMIT):
                self.assertEqual(self.post("/login",email=self.email,password="wrong").status_code,401)
            self.assertEqual(self.post("/login",email=self.email,password=PW).status_code,429)
        with patch("auth.time",return_value=9901):
            self.assertEqual(self.post("/login",email=self.email,password=PW).status_code,303)
