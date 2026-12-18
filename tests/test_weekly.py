from unittest.mock import patch
import re
from support import (Case, app, db, User, TERMS_VERSION, PRIVACY_VERSION, PW,
                     diag, Activity, AdminGrant, Failure)


class Weekly(Case):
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
        for page in ("/timer", path, "/dots/", "/reminders/"):
            self.assertIn(b">Journal</a>", self.client.get(page).data)
