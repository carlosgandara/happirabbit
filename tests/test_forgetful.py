"""Forgetful Rabbit uses the same disposable fixtures as the platform."""
import unittest
import test_platform as platform


class SavedItems(unittest.TestCase):
    setUp = platform.Platform.setUp
    register = platform.Platform.register
    post = platform.Platform.post
    rendered_fields = platform.Platform.rendered_fields
    path = "/forgetful/"

    def submit(self, action, status=303, page=None, **values):
        path = page or self.path
        form = self.rendered_fields(path, action)
        response = self.client.post(path, data=dict(form, **values))
        self.assertEqual(response.status_code, status)
        return response.text

    def test_forgetful_lifecycle(self):
        path = self.path
        archive = path+"archive"
        self.assertIn(self.client.get(path).status_code, (302,303))
        self.register("items@example.invalid")
        self.assertIn("Save your first item", self.client.get(path).text)
        form = dict(self.rendered_fields(path, "create"), name="Docs", content="example.org/help")
        self.assertEqual(self.client.post(path, data=dict(form, csrf_token="wrong")).status_code, 400)
        self.submit("create", 400, name="Docs", kind="link", content="javascript:alert(1)")
        for _ in range(2):
            self.assertEqual(self.client.post(path, data=form).status_code, 303)
        self.assertEqual(self.client.get(path).text.count('href="https://example.org/help"'), 1)
        self.submit("favorite")
        self.assertIn("<h2>Favorites</h2>", self.client.get(path).text)
        self.submit("unfavorite")
        item = self.rendered_fields(path, "favorite")["id"]
        self.assertEqual(self.post(path, action="use", id=item).status_code, 204)
        self.assertIn("Recently used", self.client.get(path).text)
        self.submit("edit", page=path+"saved", name="Dentist", content="(555) 555-0100")
        self.assertIn("tel:5555550100", self.client.get(path).text)
        self.submit("archive", page=path+"saved")
        self.submit("restore", page=archive)
        self.submit("archive", page=path+"saved")
        self.assertNotIn("tel:5555550100", self.client.get(path).text)
        self.submit("delete", 400, page=archive)
        self.submit("delete", page=archive, confirm="yes")
        self.assertNotIn("555-0100", self.client.get(archive).text)

    def test_forgetful_search_and_ownership(self):
        path = self.path
        self.register("private-items@example.invalid")
        for kind, content in [("address","101 Main St"),("prompt","<script>secret prompt</script>"),("note","10% off")]:
            self.submit("create", name=kind, kind=kind, content=content)
        self.assertIn("query=101+Main+St", self.client.get(path).text)
        result = self.submit("search",200,q="SECRET", category="prompt")
        self.assertIn("&lt;script&gt;secret", result)
        self.assertNotIn("101 Main", result)
        self.assertNotIn("secret prompt", self.submit("search",200,q="%"))
        target = self.rendered_fields(path,"favorite")["id"]
        self.client=platform.app.test_client()
        self.register("different-items@example.invalid")
        self.assertNotIn("secret prompt", self.submit("search",200,q="secret"))
        for action in ("archive", "favorite", "use", "edit"):
            self.assertEqual(self.post(path, action=action, id=target, name="Other", content="Other").status_code,404)
