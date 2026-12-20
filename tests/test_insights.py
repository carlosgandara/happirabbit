from datetime import datetime
from zoneinfo import ZoneInfo

from modules.insights import summarize
from support import Case, app, engine


class Insights(Case):
    def test_personal_day(self):
        url = "/insights/?tz=UTC"
        self.assertNotEqual(self.client.get(url).status_code,200)
        self.register(self.email)
        self.assertIn("No time tracked today",self.client.get(url).text)
        form = dict(self.rendered_fields("/weekly/week","create"),name="Read books",unit="pages",target=100)
        self.assertEqual(self.client.post("/weekly/week",data=form).status_code,303)
        form = dict(self.rendered_fields("/dots/dots","create"),name="Organize closet",color="#99e1c6")
        self.client.post("/dots/dots",data=form)
        with engine.connect() as c:
            dot = c.exec_driver_sql("SELECT id FROM dots").scalar_one()
        self.json_post("/start",color="blue")
        self.client.post("/dots/",data=dict(self.rendered_fields("/dots/","log"),id=dot))
        self.assertIn("Organize closet",self.client.get(url).text)
        self.json_post("/stop",color="blue")
        page = self.client.get(url).text
        self.assertIn("Organize closet",page)
        self.assertNotIn("Read books",page)
        self.client = app.test_client()
        self.register("other-insights@example.invalid")
        other = self.client.get(url).text
        self.assertNotIn("Organize closet",other)
        self.assertNotIn("Read books",other)
        self.assertIn("No time tracked today",other)

    def test_group_and_clip(self):
        start = datetime(2026,12,19)
        rows = [("watch",1,"Read",start.replace(hour=10),None),
                ("log",1,"Walk",start.replace(hour=8),start.replace(hour=9)),
                ("log",2,"Read",start.replace(day=18,hour=23),start.replace(minute=30))]
        groups,items,total = summarize(rows,start,start.replace(hour=11),ZoneInfo("UTC"))
        self.assertEqual(total,9000)
        self.assertEqual(groups[0]["duration"],"1 hr 30 min")
        self.assertEqual(groups[0]["share"],60)
        self.assertTrue(items["watch",1]["running"])
        self.assertEqual(items["log",2]["start"],"12:00 AM")
