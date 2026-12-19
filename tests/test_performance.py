from unittest.mock import patch
import re
from support import (Case, app, db, User, TERMS_VERSION, PRIVACY_VERSION, PW,
                     diag, Activity, AdminGrant, Failure)


class Performance(Case):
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
