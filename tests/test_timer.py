import csv
from datetime import UTC,datetime,timedelta
from io import StringIO
from zoneinfo import ZoneInfo
from dashboard_time import local_boundary,gap_input_time
from models import Log,TimerSession
from support import app,db,Case,User


class Timers(Case):
    def test_timer_stop_retry_journal_and_export(self):
        self.register(self.email)
        self.assertEqual(self.json_post("/start",color="blue").status_code,200)
        self.assertEqual(self.json_post("/start",color="green").status_code,409)
        with app.app_context():
            row=TimerSession.query.one()
            row.start_time=datetime.now(UTC).replace(tzinfo=None)-timedelta(minutes=2)
            db.session.commit()
        active=self.client.get("/active-timer").json
        fields=dict(color="blue",start_time=active["start_time"])
        self.assertEqual(self.json_post("/stop",color="blue",start_time="stale").status_code,409)
        result=self.json_post("/stop",**fields)
        self.assertGreaterEqual(result.json["duration_seconds"],120)
        self.assertEqual(self.json_post("/stop",**fields).status_code,409)
        with app.app_context():
            day=Log.query.one().timestamp.date()
        self.assertEqual(self.client.get("/api/logs/"+str(day)).json[0]["activity"],"Work")
        self.assertFalse(self.client.get("/active-timer").json["active"])

    def test_countdown_cancel_and_repeated_stop(self):
        self.register(self.email)
        self.assertEqual(self.json_post("/start",color="blue",minutes=0).status_code,400)
        timer=self.json_post("/start",color="blue",minutes=5).json
        self.assertEqual(self.json_post("/start",color="red").status_code,409)
        for _ in range(2):
            self.assertEqual(self.json_post("/stop",token=timer["token"]).status_code,200)
        with app.app_context():
            self.assertEqual(Log.query.count(),1)

    def test_local_midnight_split_and_csv_formula_escaping(self):
        self.register(self.email)
        with app.app_context():
            db.session.add(Log(owner_id=User.query.one().id,color="blue",activity="=sample",duration=120,
                               timestamp=datetime(2026,1,2,8,1)))
            db.session.commit()
        for day in ("2026-01-01","2026-01-02"):
            res=self.client.get("/profile/time-report",query_string=dict(
                period="custom",start=day,end=day,format="csv",tz="America/Los_Angeles"))
            rows=list(csv.reader(StringIO(res.data.decode("utf-8-sig"))))
            self.assertEqual(len(rows),2)
            self.assertEqual(rows[1][0],"'=sample")
            self.assertEqual(rows[1][3:5],["60","America/Los_Angeles"])

    def test_spring_forward_and_fall_back(self):
        from datetime import time
        zone=ZoneInfo("America/Los_Angeles")
        for day,hours,wall in [(datetime(2026,3,8),23,time(2,30)),(datetime(2026,11,1),25,time(1,30))]:
            bounds=local_boundary(day,zone),local_boundary(day+timedelta(days=1),zone)
            self.assertEqual(bounds[1]-bounds[0],timedelta(hours=hours))
            with self.assertRaises(ValueError):
                gap_input_time(day,wall,zone,bounds)
