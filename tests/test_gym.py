import unittest
import test_platform as platform


class Gym(unittest.TestCase):
    setUp = platform.Platform.setUp
    register = platform.Platform.register
    post = platform.Platform.post
    rendered_fields = platform.Platform.rendered_fields
    path = "/gym/"

    def send(self, action, page="", status=303, **values):
        path = self.path + page
        form = self.rendered_fields(path, action)
        self.assertEqual(self.client.post(path, data=dict(form, **values)).status_code, status)

    def test_gym_bulk_and_single(self):
        self.assertIn(self.client.get(self.path).status_code, (302,303))
        self.register("lifts@example.invalid")
        self.send("create","exercises",name="Bench press",kind="weight")
        form = dict(self.rendered_fields(self.path, "log"), reps="10", sets="3", weight="135")
        for change in (dict(csrf_token="bad"),dict(reps="1.2"),dict(sets="0"),dict(weight="-1")):
            self.assertEqual(self.client.post(self.path,data=dict(form,**change)).status_code,400)
        for _ in range(2):
            self.assertEqual(self.client.post(self.path,data=form).status_code,303)
        self.send("log",reps=8,sets=1,weight=155)
        dashboard = self.client.get(self.path).text
        self.assertEqual(dashboard.count('<button class="tile" type="button"'), 1)
        for duplicate in ("lb lifted", "Today's entries", "Add exercise", 'value="edit"', 'value="create"'):
            self.assertNotIn(duplicate, dashboard)
        self.assertEqual(self.post(self.path, action="create", name="Extra", kind="reps").status_code, 400)
        journal = self.client.get(self.path+"journal").text
        for total in ("4 sets","38 reps","5,290 lb lifted"):
            self.assertEqual(journal.count(total),2)
        progress = self.client.get(self.path+"progress").text
        self.assertIn("155 lb",progress)
        self.assertIn("1 day trained",journal)
        self.assertIn("View individual sets",journal)
        self.assertIn("Weight lifted (lb) this week",progress)
        self.assertNotIn("new personal record",progress)
        self.assertNotIn("+ Set", dashboard)
        self.assertEqual(self.client.post(self.path,data=dict(form,action="repeat")).status_code,400)
        self.send("log",reps=8,sets=1,weight=155)
        self.send("undo")
        self.assertIn("5,290 lb lifted", self.client.get(self.path+"journal").text)
        self.send("edit","journal",weight="135.5",reps=10)
        self.assertIn("5,295 lb lifted",self.client.get(self.path+"journal").text)
        self.send("archive","exercises")
        self.assertNotIn("Log Bench",self.client.get(self.path).text)
        self.send("restore","exercises")
        self.send("delete","exercises",status=400)
        self.send("delete","exercises",confirm="yes")
        self.assertIn("Bench press",self.client.get(self.path+"journal").text)

    def test_history_query_budget(self):
        import sqlite3
        from pathlib import Path
        from modules.gym.routes import PRIOR_BEST
        root=Path(__file__).resolve().parents[1]/"migrations"
        conn=sqlite3.connect(":memory:")
        self.addCleanup(conn.close)
        conn.executescript((root/"004_gym.sql").read_text())
        for sql in (root/"006_resource_indexes.sql").read_text().split(";"):
            if " ON gym_sets" in sql:
                conn.execute(sql)
        conn.executemany("""INSERT INTO gym_sets(owner,exercise,name,kind,occurred,batch,position,amount,weight)
                            VALUES(?,?,'Lift','weight',?,'test',?,10,?)""",
                         ((owner,i%10,i,i,i) for owner in [1,2] for i in range(2000)))
        args=(1,1,1,1,1500)
        plan=conn.execute("EXPLAIN QUERY PLAN "+PRIOR_BEST,args).fetchall()
        self.assertTrue(any("gym_best" in step[-1] for step in plan))
        rows=conn.execute(PRIOR_BEST,args).fetchall()
        self.assertEqual(len(rows),10)
        self.assertEqual([row[-1] for row in rows],list(range(1490,1500)))

    def test_gym_undo_and_isolation(self):
        self.register("pushups@example.invalid")
        self.send("create","exercises",name="Push-ups",kind="reps")
        self.send("log",reps=20,sets=3)
        self.send("undo")
        self.assertIn("No workouts",self.client.get(self.path+"journal").text)
        self.send("log",reps=20,sets=3)
        self.assertIn("60 reps",self.client.get(self.path+"journal").text)
        other=self.rendered_fields(self.path+"journal","edit")["id"]
        self.client=platform.app.test_client()
        self.register("different-gym@example.invalid")
        self.assertNotIn("Push-ups",self.client.get(self.path+"journal").text)
        self.assertEqual(self.post(self.path+"journal",action="remove",id=other).status_code,404)
        for kind in ["minutes","miles"]:
            self.send("create","exercises",name="Treadmill",kind=kind)
            self.send("log",**{kind:"2.5"})
            self.assertIn("2.5", self.client.get(self.path+"progress").text)
            self.send("delete","exercises",confirm="yes")
