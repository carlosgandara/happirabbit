from unittest.mock import patch
import re
from support import (Case, app, db, User, TERMS_VERSION, PRIVACY_VERSION, PW,
                     diag, Activity, AdminGrant, Failure)


class Weekly(Case):
    def test_minutes(self):
        self.register("minutes@example.invalid")
        path = "/weekly/"
        create = dict(self.rendered_fields(path, "create"), name="Walk", unit="hours", target=3)
        self.assertEqual(self.client.post(path, data=create).status_code, 303)
        self.assertIn(b"Amount in minutes", self.client.get(path).data)
        for minutes, expected in [(20,"20 min"), (20,"40 min"), (20,"1 hr"), (80,"2 hr 20 min")]:
            log = dict(self.rendered_fields(path, "log"), minutes=minutes)
            self.assertEqual(self.client.post(path, data=log).status_code, 303)
            self.assertIn(expected+" of 3 hr", self.client.get(path).get_data(as_text=True))
        journal = "/weekly/journal"
        self.assertIn(b'name="minutes" value="80"', self.client.get(journal).data)
        edit = dict(self.rendered_fields(journal,"edit-entry"), minutes=60)
        self.assertEqual(self.client.post(journal, data=edit).status_code, 303)
        self.assertIn(b"2 hr of 3 hr", self.client.get(path).data)

    def test_optional_plan(self):
        import json
        from support import engine
        self.register("plans@example.invalid")
        path = "/weekly/"
        create = dict(self.rendered_fields(path, "create"), name="Water", unit="visits", target=3)
        actions = ["Buy water", "Keep bottle nearby", "Drink before lunch"]
        self.assertEqual(self.client.post(path, data=dict(create, plan=actions+["extra"])).status_code, 400)
        self.assertEqual(self.client.post(path, data=dict(create, plan=actions)).status_code, 303)
        self.assertIn(b"Which part of your plan helped?", self.client.get(path).data)
        log = dict(self.rendered_fields(path, "log"), amount=1)
        self.assertEqual(self.client.post(path, data=dict(log, helped="Unknown")).status_code, 400)
        self.assertEqual(self.client.post(path, data=dict(log, helped=actions[:2])).status_code, 303)
        with engine.connect() as conn:
            self.assertEqual(json.loads(conn.exec_driver_sql("SELECT actions FROM weekly_log_plans").scalar_one()), actions[:2])
        self.assertEqual(self.client.post(path, data=self.rendered_fields(path, "undo")).status_code, 303)
        with engine.connect() as conn:
            self.assertEqual(conn.exec_driver_sql("SELECT count(*) FROM weekly_log_plans").scalar(), 0)

    def test_weekly_quick_actions(self):
        self.register("quick@example.invalid")
        path = "/weekly/"
        self.assertIn(b"Create a goal", self.client.get(path).data)
        create = self.rendered_fields(path, "create")
        self.assertEqual(self.client.post(path, data=dict(create, name="Gym", unit="visits", target=3)).status_code, 303)
        for amount in ("2", "1"):
            log = self.rendered_fields(path, "log")
            self.assertEqual(self.client.post(path, data=dict(log, amount=amount)).status_code, 303)
        undo = self.rendered_fields(path, "undo")
        self.assertEqual(self.client.post(path, data=undo).status_code, 303)
        self.assertIn(b"2 of 3 visits", self.client.get(path).data)
        self.assertIn(b"Tap an activity to start", self.client.get("/timer").data)
        self.assertIn(b">History</a>", self.client.get("/reminders/").data)
        for page in ("/timer", path, "/dots/"):
            self.assertIn(b">Journal</a>", self.client.get(page).data)
