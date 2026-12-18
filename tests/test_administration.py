from unittest.mock import patch
import re
from support import (Case, app, db, User, TERMS_VERSION, PRIVACY_VERSION, PW,
                     diag, Activity, AdminGrant, Failure)


class Administration(Case):
    def test_admin(self):
        page=self.register(diag.ADMIN,True)
        self.assertIn(b"Switch mode",page.data)
        self.assertEqual(self.client.get("/admin").status_code,403)
        self.assertIn(b"Administrator",self.client.get("/choose").data)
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
