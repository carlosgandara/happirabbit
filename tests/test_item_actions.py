import unittest
from datetime import UTC, datetime, timedelta
import test_platform as platform


class Management(unittest.TestCase):
    setUp = platform.Platform.setUp
    register = platform.Platform.register
    post = platform.Platform.post
    rendered_fields = platform.Platform.rendered_fields

    def submit(self, path, action, **values):
        form = self.rendered_fields(path, action)
        result = self.client.post(path, data=dict(form, **values))
        self.assertIn(result.status_code, (302,303), (path,action))

    def test_item_actions(self):
        self.register("archive-test@example.invalid")
        future = (datetime.now(UTC)+timedelta(days=3)).strftime("%Y-%m-%dT%H:%M")
        for path, data in [
            ("/settings",None),
            ("/weekly/week",dict(name="Read",unit="pages",target=5)),
            ("/dots/dots",dict(name="Trip",color="#99e1c6")),
            ("/reminders/reminders",dict(name="Call",when=future,cadence="daily")),
            ("/food/foods",dict(name="Rice")),
            ("/forgetful/saved",dict(name="Idea",content="Thought")),
            ("/gym/exercises",dict(name="Curls",kind="weight"))]:
            with self.subTest(path=path):
                if data:
                    self.submit(path,"create",**data)
                page = self.client.get(path).text
                for label in (">Archive<",">Delete<"):
                    self.assertIn(label,page)
                fields = self.rendered_fields(path,"delete")
                self.assertEqual(self.client.post(path,data=fields).status_code,400)
                self.submit(path,"archive")
                archived = "/forgetful/archive" if path=="/forgetful/saved" else path
                self.assertIn(">Restore<",self.client.get(archived).text)
                self.assertIn(">Delete<",self.client.get(archived).text)
                if path=="/reminders/reminders":
                    self.assertNotIn("Call",self.client.get("/reminders/").text)
                self.submit(archived,"restore")
                if path=="/reminders/reminders":
                    self.assertIn(">Resume<",self.client.get(path).text)
                self.submit(path,"delete",confirm="yes")
