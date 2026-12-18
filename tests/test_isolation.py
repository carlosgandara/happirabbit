from datetime import datetime, UTC, timedelta
from support import Case,app,db,PW


class Ownership(Case):
    def test_seven_apps_deny_foreign_records_and_preserve_owner(self):
        self.register("owner-a@example.invalid")
        when=(datetime.now(UTC)+timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
        paths=[
            ("/weekly/week","goals",dict(unit="visits",target=2)),
            ("/dots/dots","dots",dict(color="#99e1c6")),
            ("/food/foods","foods",dict(calories=300)),
            ("/gym/exercises","gym_exercises",dict(kind="reps")),
            ("/forgetful/saved","saved_items",dict(kind="note",content="owner only")),
            ("/reminders/reminders","reminders",dict(when=when,cadence="never"))]
        ids={}
        for path,table,fields in paths:
            create=self.rendered_fields(path,"create")
            result=self.client.post(path,data={**create,**fields,"name":"Private sample"})
            self.assertEqual(result.status_code,303,path)
            with app.app_context():
                ids[path]=db.session.scalar(db.text("SELECT id FROM "+table))
        self.assertEqual(self.json_post("/start",color="blue").status_code,200)
        original=self.client
        self.client=app.test_client()
        self.register("owner-b@example.invalid")
        for path,table,_ in paths:
            with self.subTest(path=path):
                self.assertNotIn("Private sample",self.client.get(path).text)
                result=self.post(path,action="delete",id=ids[path],revision=1,confirm="yes")
                self.assertIn(result.status_code,(400,403,404,409))
                self.assertIn("Private sample",original.get(path).text)
        self.assertFalse(self.client.get("/active-timer").json["active"])
        self.assertEqual(self.json_post("/stop",color="blue").status_code,409)
        self.assertTrue(original.get("/active-timer").json["active"])
        self.assertEqual(self.post("/profile/delete",current_password=PW,confirm_delete="1").status_code,303)
        self.assertTrue(original.get("/active-timer").json["active"])
        self.client=original
        self.assertEqual(self.post("/profile/delete",current_password=PW,confirm_delete="1").status_code,303)
        with app.app_context():
            for table in [p[1] for p in paths]+["timer_sessions"]:
                self.assertEqual(db.session.scalar(db.text("SELECT count(*) FROM "+table)),0,table)
