from datetime import datetime, UTC, timedelta
from types import SimpleNamespace
from unittest.mock import patch
import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import auth
from support import Case,app,db,User,PW


class Boundaries(Case):
    def test_signed_out_routes_and_csrf_across_apps(self):
        paths=("/timer","/weekly/","/dots/","/reminders/","/gym/","/food/","/forgetful/",
               "/profile","/export-database","/admin","/admin/live","/weekly/backup","/dots/backup")
        for path in paths:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).location,"/login")
        self.register(self.email)
        for path in ("/start","/weekly/","/dots/","/reminders/","/gym/","/food/","/forgetful/",
                     "/profile/delete","/profile/password","/logout","/interaction"):
            for form in ({},{"csrf_token":"wrong"}):
                with self.subTest(path=path):
                    r=self.client.post(path,data=form)
                    self.assertEqual(r.status_code,400)
                    self.assertIn("Invalid form token",r.text)

    def test_cookie_and_cache_controls(self):
        self.register(self.email)
        self.post("/logout")
        self.client.get("/login")
        with patch.dict(app.config,COOKIE_SECURE=True,SESSION_COOKIE_SECURE=True):
            response=self.post("/login",email=self.email,password=PW)
        cookies=response.headers.getlist("Set-Cookie")
        for name in ("access_token","refresh_token","session"):
            cookie=next(c for c in cookies if c.startswith(name+"="))
            for flag in ("HttpOnly","Secure","SameSite=Lax"):
                self.assertIn(flag,cookie)
        self.assertEqual(response.headers["Cache-Control"],"no-store")
        self.assertEqual(response.headers["Referrer-Policy"],"no-referrer")

    def test_verified_identity_requires_valid_signature_and_claims(self):
        issuer="https://id.example.invalid"
        key=Ed25519PrivateKey.generate()
        claims=dict(iss=issuer,aud=issuer,sub="identity",exp=datetime.now(UTC)+timedelta(minutes=2),
                    iat=datetime.now(UTC),email=self.email,emailVerified=True,role="authenticated")
        def identity(changes, signing=key):
            token=jwt.encode({**claims,**changes},signing,algorithm="EdDSA")
            return auth.verified_neon_identity(issuer,token)
        with patch("auth.neon_public_keys") as keys:
            keys.return_value.get_signing_key_from_jwt.return_value=SimpleNamespace(key=key.public_key())
            self.assertEqual(identity({}),(issuer,"identity",self.email))
            for change in (dict(iss="untrusted"),dict(aud="other"),dict(exp=0),dict(banned=True),
                           dict(emailVerified=False),dict(sub=""),dict(role="anonymous")):
                with self.subTest(change=change),self.assertRaises(jwt.InvalidTokenError):
                    identity(change)
            with self.assertRaises(jwt.InvalidTokenError):
                identity({},Ed25519PrivateKey.generate())

    def test_html_labels_are_escaped(self):
        self.register(self.email)
        label="<b>private label</b>"
        self.assertEqual(self.post("/dots/dots",action="create",name=label,color="#99e1c6").status_code,303)
        html=self.client.get("/dots/").text
        self.assertNotIn(label,html)
        self.assertIn("&lt;b&gt;private label",html)
