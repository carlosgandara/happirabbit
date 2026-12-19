from unittest.mock import patch
import re
from support import (Case, app, db, User, TERMS_VERSION, PRIVACY_VERSION, PW,
                     diag, Activity, AdminGrant, Failure)


class Performance(Case):
    @patch.dict(app.config, USAGE_ANALYTICS=True)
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
        with app.app_context(), patch.object(delivery,"REMINDER_EMAIL",True), \
                patch.object(delivery,"send") as send:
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

    def test_start_reads_state_once_and_returns_inserted_values(self):
        from sqlalchemy import event
        from support import engine
        self.register(self.email)
        for fields in ({}, {"minutes": 5}):
            statements = []

            def capture(conn, cursor, statement, params, context, many):
                statements.append(statement.lower())

            event.listen(engine, "before_cursor_execute", capture)
            try:
                response = self.json_post("/start", color="blue", **fields)
            finally:
                event.remove(engine, "before_cursor_execute", capture)
            self.assertEqual(response.status_code, 200)
            reads = [sql for sql in statements if sql.startswith("select") and
                     any(table in sql for table in ("timer_sessions", "countdowns", "color_maps"))]
            self.assertEqual(len(reads), 1, reads)
            stop = (dict(token=response.json["token"]) if fields else
                    dict(color="blue", start_time=response.json["start_time"]))
            self.assertEqual(self.json_post("/stop", **stop).status_code, 200)

    def test_simultaneous_timer_starts(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        from models import Countdown, TimerSession
        from support import engine
        clients = [Case() for _ in range(3)]
        for i, client in enumerate(clients):
            client.client = app.test_client()
            client.register(f"timer-race-{i}@example.invalid")
        with app.app_context():
            owner = User.query.filter_by(email="timer-race-0@example.invalid").one().id
            # Legacy explicitly assigned ID at the next sequence position.
            with engine.begin() as conn:
                conn.exec_driver_sql("ALTER SEQUENCE timer_sessions_id_seq RESTART WITH 1")
            db.session.add(TimerSession(id=1,owner_id=owner,color="blue",activity="Legacy"))
            db.session.commit()
        for model, fields in [(TimerSession,{}),(Countdown,{"minutes":5})]:
            barrier = Barrier(2)
            def start(client):
                barrier.wait(timeout=5)
                return client.json_post("/start",color="blue",**fields)
            with ThreadPoolExecutor(2) as pool:
                replies=list(pool.map(start,clients[1:]))
            self.assertEqual([r.status_code for r in replies],[200,200])
            with app.app_context():
                self.assertEqual(model.query.filter(model.owner_id!=owner).count(),2)
                self.assertEqual(db.session.get(TimerSession,1).activity,"Legacy")
            for client, response in zip(clients[1:],replies):
                data = (dict(token=response.json["token"]) if fields else
                        dict(color="blue",start_time=response.json["start_time"]))
                self.assertEqual(client.json_post("/stop",**data).status_code,200)
