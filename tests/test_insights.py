from html import unescape
import re
from urllib.parse import parse_qs, urlsplit
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from modules.insights import discoveries, summarize, history_window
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

    def test_year_calendar(self):
        today=datetime.now(ZoneInfo("America/Los_Angeles")).date()
        period=0
        while history_window(today,period)[0]>date(2024,2,29):
            period+=1
        start,stop=history_window(today,period)
        number=(date(2024,2,29)-start).days+1
        url=f"/insights/year?tz=America/Los_Angeles&period={period}"
        self.assertNotEqual(self.client.get(url).status_code,200)
        self.register(self.email)
        self.assertIn("Create a dot",self.client.get(url).text)
        form=dict(self.rendered_fields("/dots/dots","create"),name="Learning",color="#99e1c6")
        self.client.post("/dots/dots",data=form)
        with engine.begin() as c:
            dot=c.exec_driver_sql("select id from dots").scalar_one()
            uid=c.exec_driver_sql("select owner from dots").scalar_one()
            log=c.exec_driver_sql("insert into logs(owner_id,color,activity,duration,timestamp) values(%s,'blue','Reading',1800,'2024-03-01 07:59') returning id",(uid,)).scalar_one()
            for i in range(2):
                stamp=int(datetime(2024,3,1,7,45+i,tzinfo=ZoneInfo("UTC")).timestamp()*1000)
                event=c.exec_driver_sql("insert into events(dot,occurred,receipt) values(%s,%s,%s) returning id",(dot,stamp,str(i))).scalar_one()
                c.exec_driver_sql("insert into timer_dots(event,log_id) values(%s,%s)",(event,log))
            c.exec_driver_sql("insert into dot_event_details(event,completed,duration) values(%s,%s,1800)",(event,'["Book"]'))
            c.exec_driver_sql("insert into dot_earnings(event,cents,earned) values(%s,4000,2000)",(event,))
        overview=self.client.get(url+f"&day={number}").text
        self.assertIn("February 29, 2 activities",overview)
        self.assertIn("Reading · Timer <b>30 min",overview)
        self.assertIn("Learning · Dot <b>2 events",overview)
        self.assertIn("February 29, 30 min",self.client.get(url+"&timer=Reading").text)
        mixed=url+f"&pick=d:{dot}&pick=t:Reading&day={number}"
        def period_link(html, label):
            href = re.search(r'<a href="([^"]+)"[^>]*>[^<]*' + label, html)
            self.assertIsNotNone(href)
            return unescape(href[1])

        comparison=self.client.get(mixed).text
        earlier = period_link(comparison, "Earlier")
        query = parse_qs(urlsplit(earlier).query)
        self.assertEqual(query["pick"], [f"d:{dot}", "t:Reading"])
        self.assertNotIn("day", query)
        self.assertEqual(query["period"], [str(period+1)])
        prior = self.client.get(earlier)
        self.assertEqual(prior.status_code, 200)
        self.assertEqual(prior.text.count('class="heat"'), 2)
        returned = self.client.get(period_link(prior.text, "Later")).text
        self.assertIn("February 29, 30 min", returned)
        self.assertIn("February 29, 2 events", returned)
        self.assertEqual(comparison.count('class="heat"'),2)
        self.assertLess(comparison.index("<h2>Learning · Dot"),comparison.index("<h2>Reading · Timer"))
        self.assertIn("Reading · Timer <b>30 min",comparison)
        self.assertIn("Learning · Dot <b>2 events",comparison)
        self.assertIn("February 29, 30 min",comparison)
        self.assertIn("February 29, 2 events",comparison)
        self.assertEqual(self.client.get(mixed+"&pick=t:Reading").text.count('class="heat"'),2)
        url+=f"&dot={dot}"
        page=self.client.get(url+f"&day={number}&mode=earnings").text
        for value in ("February 29, $20.00","Book","$40.00/hr","Linked time<b>30 min","Occurrences<b>2","Days recorded<b>1</b>"):
            self.assertIn(value,page)
        previous = period_link(page, "Earlier")
        later = period_link(self.client.get(previous).text, "Later")
        self.assertIn("February 29, $20.00", self.client.get(later).text)
        self.assertEqual(page.count('<a class="level'),(stop-start).days)
        self.assertIn("February 29, 2 events",self.client.get(url).text)
        empty=self.client.get(url.replace(f"period={period}",f"period={period+1}")).text
        self.assertNotIn("February 29",empty)
        self.assertNotIn("Linked time",empty)
        self.assertNotIn("Earnings",empty)
        self.client=app.test_client()
        self.register("other-year@example.invalid")
        self.assertEqual(self.client.get(mixed).status_code,404)
        self.assertEqual(self.client.get("/insights/year?tz=UTC&period=1&pick=t:Reading").status_code,404)
        self.assertNotIn("Learning",self.client.get(url+"&dot="+str(dot)).text)

    def test_overnight_history(self):
        self.register(self.email)
        today=datetime.now(ZoneInfo("UTC")).date()
        start,stop=history_window(today,0)
        self.assertEqual(history_window(today,1)[1],start)
        self.assertLessEqual((stop-start).days,92)
        with engine.begin() as c:
            c.exec_driver_sql("insert into logs(owner_id,color,activity,duration,timestamp) select id,'blue','Sleep',28800,%s from users",(datetime.combine(today,datetime.min.time()).replace(hour=6),))
        page=self.client.get("/insights/year?tz=UTC&timer=Sleep").text
        self.assertIn(f"{today:%B %d}, 6 hr",page)
        self.assertIn(f"{today-timedelta(days=1):%B %d}, 2 hr",page)
        self.assertNotIn("Sleep",self.client.get("/insights/year?tz=UTC&period=1").text)

    def test_discoveries(self):
        days=[date(2024,1,1)+timedelta(days=i) for i in range(366)]
        totals={n:(2,3600,2000) for n in (1,8,15,22,29,36,50)}
        totals[36]=(1,1800,15000)
        notes=dict(discoveries(days,totals,days[60]))
        self.assertIn("11 days since",notes["Longer gap"])
        self.assertIn("70% fewer",notes["Consistency"])
        self.assertIn("$70.00 more",notes["Earnings"])
        self.assertIn("3 hr 30 min less",notes["Linked time"])
        self.assertIn("Mondays",notes["Weekday pattern"])
        self.assertIn("January",notes["Monthly pattern"])
        totals[59]=(1,0,0)
        self.assertIn("Routine",dict(discoveries(days,totals,days[60])))
        self.assertEqual(discoveries(days,{1:(1,None,None)},days[60]),[])
        self.assertNotIn("Longer gap",dict(discoveries(days,totals,date(2025,1,1))))
