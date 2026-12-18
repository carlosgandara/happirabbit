import json
from datetime import datetime,timedelta
from unittest.mock import patch
from cryptography.fernet import Fernet,InvalidToken
from sqlalchemy import text
from modules import consent,maintenance
from support import Case,app,db,User,PW,TERMS_VERSION,PRIVACY_VERSION


class Receipts(Case):
    def test_closure_retains_only_consent_and_expires_it(self):
        self.client.environ_base.update(HTTP_USER_AGENT="TestBrowser/1",REMOTE_ADDR="192.0.2.33",
                                        HTTP_X_FORWARDED_FOR="192.0.2.99")
        self.register(self.email)
        self.post("/dots/dots",action="create",name="Private item",color="#99e1c6")
        with app.app_context():
            uid=User.query.filter_by(email=self.email).one().id
        for fields in (dict(current_password=PW),dict(current_password="wrong",confirm_delete="1")):
            self.assertEqual(self.post("/profile/delete",**fields).status_code,400)
        self.assertEqual(self.post("/profile/delete",current_password=PW,confirm_delete="1").status_code,303)
        self.assertEqual(self.client.get("/timer").location,"/login")
        with app.app_context():
            self.assertIsNone(db.session.get(User,uid))
            for table in ("goals","dots","reminders","foods","saved_items","gym_sets","logs",
                          "login_sessions","policy_acceptances","neon_identities"):
                self.assertEqual(db.session.scalar(text("SELECT count(*) FROM "+table)),0,table)
            owner,raw,closed,end=db.session.execute(text(
                "SELECT owner,evidence,closed_at,expires_at FROM consent_receipts")).one()
            self.assertIsNone(owner)
            self.assertNotIn(self.email,raw)
            with self.assertRaises(InvalidToken):
                Fernet(Fernet.generate_key()).decrypt(raw.encode())
            data=json.loads(app.extensions["consent"].decrypt(raw.encode()))
            self.assertEqual((data["account_id"],data["email"],data["ip"]),(uid,self.email,"192.0.2.33"))
            self.assertEqual(data["device"]["User-Agent"],"TestBrowser/1")
            self.assertEqual(len(data["fingerprint"]),64)
            self.assertEqual((data["terms"],data["privacy"]),(TERMS_VERSION,PRIVACY_VERSION))
            self.assertTrue(data["age_confirmed"] and data["policy_agreed"] and data["accepted_at"])
            for private in ("Private item",PW,"192.0.2.99"):
                self.assertNotIn(private,str(data))
            closed,end=map(lambda d:datetime.fromisoformat(str(d)),(closed,end))
            self.assertEqual(end,consent.expiry(closed))
            db.session.remove()
            maintenance.purge(end-timedelta(seconds=1))
            self.assertEqual(db.session.scalar(text("SELECT count(*) FROM consent_receipts")),1)
            db.session.remove()
            maintenance.purge(end)
            self.assertEqual(db.session.scalar(text("SELECT count(*) FROM consent_receipts")),0)

    def test_failed_closure_rolls_back_and_live_receipt_survives(self):
        self.register(self.email)
        with patch("modules.schema.delete_owned",side_effect=RuntimeError("rollback")):
            self.assertEqual(self.post("/profile/delete",current_password=PW,confirm_delete="1").status_code,500)
        self.assertEqual(self.client.get("/timer").status_code,200)
        with app.app_context():
            self.assertEqual(db.session.scalar(text("SELECT count(*) FROM consent_receipts WHERE owner IS NOT NULL AND expires_at IS NULL")),1)

    def test_calendar_rule_and_key_configuration(self):
        self.assertEqual(consent.expiry(datetime(2096,2,29)),datetime(2100,2,28))
        for key in ("","invalid"):
            with self.assertRaises(RuntimeError):
                consent.vault(key)
        for path in ("/privacy","/terms"):
            page=self.client.get(path).text
            self.assertNotIn("all four modules",page)
            self.assertIn("four years",page)
