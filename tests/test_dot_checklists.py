from datetime import datetime, timedelta, UTC
from support import Case, app, db, engine
from models import Log, TimerSession


class LinkedDots(Case):
    def setUp(self):
        super().setUp()
        self.register("dotlink@example.invalid")

    def dot(self,name,items,rate=""):
        form=self.rendered_fields("/dots/dots","create")
        response=self.client.post("/dots/dots",data=dict(form,name=name,color="#99e1c6",item=items,rate=rate))
        self.assertEqual(response.status_code,303)
        with engine.connect() as c:
            return c.exec_driver_sql("SELECT id FROM dots WHERE name=%s",(name,)).scalar_one()

    def tap(self,dot):
        return self.client.post("/dots/",data=dict(self.rendered_fields("/dots/","log"),id=dot))

    def test_checkout(self):
        dot=self.dot("Shopping",["Milk","Eggs","Bread"])
        url=self.tap(dot).location
        form=self.rendered_fields(url,"finish")
        self.assertEqual(self.client.post("/dots/",data=dict(form,action="draft",checked="Milk")).status_code,204)
        self.assertIn('value="Milk" checked',self.client.get(self.tap(dot).location).text)
        form.update(checked=["Milk","Eggs"])
        self.assertEqual(self.client.post("/dots/",data=form).status_code,303)
        self.assertEqual(self.client.post("/dots/",data=form).status_code,409)
        self.assertIn("Milk · Eggs",self.client.get("/dots/journal").text)
        self.assertNotIn('value="Milk" checked',self.client.get(self.tap(dot).location).text)
        with engine.connect() as c:
            self.assertEqual(c.exec_driver_sql("select count(*) from events").scalar(),1)

    def test_gym(self):
        gym=self.dot("UFC Gym",["Boxing","Kicks","Cardio"])
        other=self.dot("Coffee",[])
        self.assertEqual(self.json_post("/start",color="blue",dot_id=gym).status_code,200)
        with app.app_context():
            TimerSession.query.one().start_time=datetime.now(UTC).replace(tzinfo=None)-timedelta(minutes=80)
            db.session.commit()
        self.tap(other)
        with app.app_context():
            self.assertEqual(TimerSession.query.count(),1)
        url=self.tap(gym).location
        with app.app_context():
            self.assertEqual(TimerSession.query.count(),0)
            self.assertAlmostEqual(Log.query.one().duration,4800,delta=4)
        self.assertIn("Timer stopped",self.client.get(url).text)
        self.assertEqual(self.json_post("/start",color="blue",dot_id=gym).status_code,409)
        form=self.rendered_fields(url,"finish")
        self.assertEqual(self.client.post("/dots/",data=dict(form,checked=["Boxing","Kicks"])).status_code,303)
        journal=self.client.get("/dots/journal").text
        self.assertIn("Boxing · Kicks",journal)
        self.assertIn("1 hr 20 min",journal)
        # Timer stops have whole-second precision. Earlier taps can have milliseconds.
        with engine.begin() as c:
            c.exec_driver_sql("UPDATE events SET occurred=(SELECT occurred FROM events WHERE dot=%s)+50 WHERE dot=%s",(gym,other))
        timeline=self.client.get("/dashboard?tz=UTC").text
        self.assertLess(timeline.index("Coffee</div>"),timeline.index("UFC Gym</div>"))
        self.assertEqual(self.json_post("/start",color="blue",dot_id=gym).status_code,200)

    def test_no_list_and_stop_fallback(self):
        dot=self.dot("Gym",[])
        self.assertEqual(self.json_post("/start",color="blue",dot_id=dot+999).status_code,400)
        self.assertEqual(self.json_post("/start",color="blue",dot_id=dot).status_code,200)
        self.assertEqual(self.json_post("/stop",color="blue").status_code,200)
        self.assertEqual(self.json_post("/start",color="blue",dot_id=dot,minutes=10).status_code,200)
        self.assertEqual(self.tap(dot).location,"/dots/")
        with app.app_context():
            self.assertEqual(Log.query.count(),2)
        with engine.connect() as c:
            self.assertEqual(c.exec_driver_sql("select count(*) from dot_timer_links").scalar(),0)
            self.assertEqual(c.exec_driver_sql("select count(*) from dot_event_details").scalar(),2)

    def test_advanced_switch(self):
        self.dot("Gym",[])
        checked='id="finish-with-dot" checked'
        self.assertNotIn(checked,self.client.get("/settings").text)
        self.assertNotIn("finish-with-dot",self.client.get("/timer").text)
        self.assertNotIn('id="link-picker"',self.client.get("/timer").text)
        path="/timer/finish-with-dot"
        self.assertEqual(self.json_post(path,enabled="false").status_code,400)
        self.assertEqual(self.json_post(path,enabled=True).status_code,200)
        self.json_post("/start",color="blue")
        self.assertNotIn("checklist_url",self.json_post("/stop",color="blue").json)
        self.assertIn(checked,self.client.get("/settings").text)
        self.assertIn('id="link-picker"',self.client.get("/timer").text)
        self.assertEqual(self.json_post(path,enabled=False).status_code,200)
        self.assertNotIn(checked,self.client.get("/settings").text)

    def test_manual_stop(self):
        gym=self.dot("Gym",["Boxing","Kicks"])
        for extra in ({},{"minutes":10}):
            start=self.json_post("/start",color="blue",dot_id=gym,**extra).json
            stop={"token":start["token"]} if extra else {"color":"blue"}
            url=self.json_post("/stop",**stop).json["checklist_url"]
            self.assertFalse(self.client.get("/active-timer").json["active"])
            self.assertIn("Timer stopped",self.client.get(url).text)
            form=self.rendered_fields(url,"finish")
            self.assertEqual(self.client.post("/dots/",data=dict(form,checked="Boxing")).status_code,303)
            self.assertEqual(self.client.post("/dots/",data=form).status_code,409)
        self.assertIn("Boxing",self.client.get("/dots/journal").text)
        self.assertEqual(self.client.get("/dashboard?tz=UTC").text.count('class="journal-dot"'),2)
        with engine.connect() as c:
            self.assertEqual(c.exec_driver_sql("SELECT count(*) FROM logs").scalar(),2)
            self.assertEqual(c.exec_driver_sql("SELECT count(*) FROM events").scalar(),2)

    def test_multiple_dots(self):
        outside=self.dot("Outside",[])
        closet=self.dot("Closet",[])
        car=self.dot("Car",[])
        self.tap(outside)
        self.json_post("/start",color="blue")
        for dot in (closet,car):
            self.tap(dot)
            self.assertTrue(self.client.get("/active-timer").json["active"])
        self.assertEqual(self.json_post("/stop",color="blue").status_code,200)
        journal=self.client.get("/dashboard?tz=UTC").text
        self.assertEqual(journal.count('class="journal-dot"'),2)
        self.assertLess(journal.index("Closet"),journal.index("Car</div>"))
        self.assertNotIn("Outside",journal)
        self.assertIn("Outside",self.client.get("/dots/journal").text)

    def test_background_expiry(self):
        dot=self.dot("Stretch",[])
        self.json_post("/start",color="blue",dot_id=dot,minutes=1)
        with engine.begin() as c:
            c.exec_driver_sql("UPDATE countdowns SET start_time=start_time-interval '2 minutes',end_time=end_time-interval '2 minutes'")
        self.assertFalse(self.client.get("/active-timer").json["active"])
        self.assertIn("Stretch",self.client.get("/insights/?tz=UTC").text)
        with engine.connect() as c:
            self.assertEqual(c.exec_driver_sql("select count(*) from timer_dots where log_id is not null").scalar(),1)

    def test_empty_stop_skips_dot_write(self):
        from sqlalchemy import event
        self.assertEqual(self.json_post("/start",color="blue").status_code,200)
        writes=[]
        def capture(conn,cursor,statement,*args):
            if statement.strip().lower().startswith("update timer_dots"):
                writes.append(statement)
        event.listen(engine,"before_cursor_execute",capture)
        try:
            self.assertEqual(self.json_post("/stop",color="blue").status_code,200)
        finally:
            event.remove(engine,"before_cursor_execute",capture)
        self.assertFalse(writes)

    def test_hourly_review(self):
        self.review_rate([])

    def test_hourly_checklist(self):
        self.review_rate(["Invoice"])

    def review_rate(self,items):
        dot = self.dot("Work",items,"25.00")
        self.assertEqual(self.json_post("/start",color="blue",dot_id=dot).status_code,200)
        with app.app_context():
            TimerSession.query.one().start_time=datetime.now(UTC).replace(tzinfo=None)-timedelta(minutes=150)
            db.session.commit()
        url = self.tap(dot).location
        with app.app_context():
            self.assertEqual(TimerSession.query.count(),0)
        self.assertIn('value="25.00"',self.client.get(url).text)
        form = self.rendered_fields(self.tap(dot).location,"finish")
        for bad in ("", "-3", "3.123", "NaN", "1e5"):
            self.assertEqual(self.client.post("/dots/",data=dict(form,rate=bad)).status_code,400)
        finish = dict(form,rate="40",checked=items)
        self.assertEqual(self.client.post("/dots/",data=finish).status_code,303)
        self.assertIn(self.client.post("/dots/",data=finish).status_code,(404,409))
        with engine.connect() as c:
            row = c.exec_driver_sql("""SELECT r.cents,x.cents,x.earned,d.duration FROM events e
                JOIN dot_earnings x ON x.event=e.id JOIN dot_event_details d ON d.event=e.id
                JOIN dot_rates r ON r.dot=e.dot WHERE e.dot=%s""",(dot,)).one()
            self.assertEqual(tuple(row[:2]),(2500,4000))
            self.assertEqual(row.earned,(row.duration*4000+1800)//3600)
        journal = self.client.get("/dots/journal").text
        self.assertIn("$40.00/hr",journal)
        if items:
            self.assertIn("Invoice",journal)
        self.assertIn('value="25.00"',self.client.get("/dots/dots").text)
        if not items:
            self.assertNotIn("checklist",self.tap(dot).location)
