from datetime import datetime, UTC
from unittest.mock import patch
from support import Case, app
from modules.reminders import delivery
from modules.reminders.manage import following


def stamp(value):
    return int(datetime.fromisoformat(value).replace(tzinfo=UTC).timestamp()*1000)


class ReminderCalendar(Case):
    def setUp(self):
        super().setUp()
        self.register("calendar@example.invalid")
        for module in ("routes","manage","calendar_view"):
            self.enterContext(patch("modules.reminders."+module+".clock", return_value=stamp("2030-01-07T08:00")))

    def create(self, **kwargs):
        path = "/reminders/reminders"
        data = dict(self.rendered_fields(path,"create"),name="Call Mom",when="2030-01-07T10:00",cadence="weekly")
        data.update(kwargs)
        return self.client.post(path,data=data).status_code

    def test_rabbit_icons(self):
        self.assertEqual(self.create(cadence="never", icon="invalid"),400)
        for icon in ("dentist","school","tasks","bell"):
            self.assertEqual(self.create(cadence="never",icon=icon),303)
        for path in ("/reminders/","/reminders/reminders","/reminders/calendar"):
            self.assertIn("reminder-rabbits.svg#dentist",self.client.get(path).text)
        self.assertIn(">+2</small>",self.client.get("/reminders/calendar").text)
        self.assertNotIn("day-icons",self.client.get("/reminders/calendar?view=year").text)
        self.client.post("/reminders/",data=self.rendered_fields("/reminders/","done"))
        self.assertIn("reminder-rabbits.svg#dentist",self.client.get("/reminders/history").text)

    def test_recurring(self):
        self.assertEqual(self.create(weekday=["7"]),400)
        self.assertEqual(self.create(weekday=["0","2"]),303)
        page = self.client.get("/reminders/").text
        self.assertIn("Weekly · Mon, Wed",page)
        self.assertIn("Today · 10:00 AM",page)
        for view in ("month","year"):
            page = self.client.get("/reminders/calendar?view="+view+"&day=2030-01-09").text
            self.assertIn("January 09, 2030, reminders",page)
            self.assertNotIn("January 08, 2030, reminders",page)
            self.assertIn("Call Mom",page)
        done=self.rendered_fields("/reminders/","done")
        self.assertEqual(self.client.post("/reminders/",data=done).status_code,303)
        self.assertIn("Wed, Jan 09",self.client.get("/reminders/").text)
        self.assertIn("Call Mom",self.client.get("/reminders/history").text)
        self.assertIn("Call Mom · Done",self.client.get("/reminders/calendar?day=2030-01-07").text)
        self.assertEqual(self.client.post("/reminders/",data=done).status_code,409)

    def test_email_pause_and_overdue(self):
        self.assertEqual(self.create(cadence="never"),303)
        due=stamp("2030-01-07T10:00")
        with app.app_context(), patch.object(delivery,"clock",return_value=due), patch.object(delivery,"send") as send:
            self.assertEqual(delivery.poll(),1)
            send.assert_not_called()
        with patch("modules.reminders.routes.clock",return_value=stamp("2030-01-08T08:00")):
            page=self.client.get("/reminders/").text
            self.assertIn("Overdue (1)",page)
            self.assertIn("Call Mom</h2>",page.split("Overdue (1)")[1])

    def test_local_time_across_dst_and_legacy_weekly(self):
        row=dict(cadence="weekdays",days=5,zone="America/Los_Angeles",anchor="2030-03-06T10:00")
        self.assertEqual(following(row,stamp("2030-03-06T18:00")),stamp("2030-03-11T17:00"))
        row.update(cadence="weekly",days=7)
        self.assertEqual(following(row,stamp("2030-03-06T18:00")),stamp("2030-03-13T17:00"))


class Reminders(Case):
    def test_idle_scheduler(self):
        from threading import Event
        from modules.reminders import delivery

        class EndTest(Exception):
            pass

        waits = []
        def wait(delay):
            waits.append(delay)
            if len(waits)==2:
                raise EndTest
            delivery.wake(app)

        changed = Event()
        with patch.dict(app.extensions), patch.object(delivery,"Event",return_value=changed), \
             patch.object(changed,"wait",side_effect=wait), \
             patch.object(delivery,"Thread") as thread, \
             patch.object(delivery,"next_delay",side_effect=[None,3600]) as check, \
             patch.object(delivery,"poll") as poll:
            delivery.start(app)
            with self.assertRaises(EndTest):
                thread.call_args.kwargs["target"]()
            self.assertEqual(waits,[None,3600])
            self.assertEqual(check.call_count,2)
            poll.assert_not_called()

    def test_retry_identity(self):
        from modules.reminders import delivery
        from urllib.error import HTTPError
        from io import BytesIO
        import json
        row=dict(id=1,owner=10,revision=3,due=12345,name="Test",email="test@example.invalid")
        with app.app_context(),patch.object(delivery,"urlopen") as mail:
            mail.return_value.__enter__.return_value.status=201
            delivery.send(row)
            delivery.send(row)
            delivery.send(dict(row,revision=4))
            keys=[json.loads(call.args[0].data)["headers"]["idempotencyKey"] for call in mail.call_args_list]
            self.assertEqual(keys[0],keys[1])
            self.assertNotEqual(keys[0],keys[2])
            mail.side_effect=HTTPError("",400,"",{},BytesIO(b'{"code":"duplicate_parameter"}'))
            delivery.send(row)
            mail.side_effect=HTTPError("",400,"",{},BytesIO(b'{"code":"invalid_parameter"}'))
            with self.assertRaises(HTTPError):
                delivery.send(row)
