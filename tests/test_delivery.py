from datetime import datetime,UTC,timedelta
from io import BytesIO
from urllib.error import HTTPError
from unittest.mock import patch
from support import Case,app,db,TERMS_VERSION,PRIVACY_VERSION,PW,User
from modules.reminders import delivery


class Delivery(Case):
    def test_ip_rejection_and_retry_do_not_expose_credentials(self):
        self.client.get("/register")
        fields=dict(email=self.email,password=PW,policy_agreed="1",age_confirmed="1",
                    terms_version=TERMS_VERSION,privacy_version=PRIVACY_VERSION)
        error=HTTPError("",401,"",{},BytesIO(b'{"message":"unrecognised IP address confidential"}'))
        with patch("auth.urlopen",side_effect=error),self.assertLogs(app.logger,level="WARNING") as logs:
            response=self.post("/register",**fields)
        self.assertEqual(response.status_code,503)
        self.assertIn("ip_restriction",str(logs.output))
        self.assertNotIn("confidential",str(logs.output))
        self.assertNotIn(self.email,str(logs.output))
        with patch("auth.send_email") as mail:
            self.assertEqual(self.post("/register",**fields).status_code,200)
            mail.assert_called_once()
        with app.app_context():
            self.assertFalse(User.query.one().verified)

    def test_failed_send_retries_and_snooze_changes_deadline(self):
        self.register(self.email)
        due=(datetime.now(UTC)+timedelta(hours=1)).replace(second=0,microsecond=0)
        stamp=int(due.timestamp()*1000)
        self.post("/reminders/reminders",action="create",name="Reminder",
                  when=due.strftime("%Y-%m-%dT%H:%M"),cadence="never")
        with app.app_context(), patch.object(delivery,"REMINDER_EMAIL",True), \
                patch.object(delivery,"send",side_effect=[TimeoutError(),None]) as mail:
            with patch.object(delivery,"clock",return_value=stamp):
                delivery.poll()
                delivery.poll()
                self.assertEqual(mail.call_count,1)
                self.assertEqual(delivery.next_delay(),300)
            with patch.object(delivery,"clock",return_value=stamp+300000):
                delivery.poll()
                self.assertEqual(mail.call_count,2)
            key=db.session.execute(db.text("SELECT id,revision FROM reminders")).one()
            db.session.remove()
        with patch("modules.reminders.manage.clock",return_value=stamp+300000):
            action=dict(action="snooze",id=key.id,revision=key.revision)
            self.assertEqual(self.post("/reminders/",**action).status_code,303)
            self.assertEqual(self.post("/reminders/",**action).status_code,409)
        with app.app_context(),patch.object(delivery,"clock",return_value=stamp+300000):
            self.assertEqual(delivery.next_delay(),600)
