"""Forgetful Rabbit uses the same disposable fixtures as the platform."""
import unittest
import support as platform


class SavedItems(platform.Case):
    path = "/forgetful/"

    def submit(self, action, status=303, page=None, **values):
        path = page or self.path
        form = self.rendered_fields(path, action)
        response = self.client.post(path, data=dict(form, **values))
        self.assertEqual(response.status_code, status)
        return response.text

    def test_multiline_note_limit(self):
        self.register("long@example.invalid")
        self.assertIn('data-note-limit="100000"', self.client.get(self.path).text)
        def save(action, value, kind):
            path = self.path + "saved" if action == "edit" else self.path
            fields = self.rendered_fields(path, action)
            return self.client.post(path, data=dict(fields, name="Prompt", kind=kind,
                content=value.replace("\n", "\r\n")), content_type="multipart/form-data")

        text = ("abc\n" * 24999) + "done"
        self.assertEqual(save("create", text, "auto").status_code, 303)
        self.assertIn(text, self.client.get(self.path).text)
        rejected = save("edit", text + "x", "note")
        self.assertEqual(rejected.status_code, 400)
        self.assertIn("100,000", rejected.text)
        self.assertIn(text, self.client.get(self.path).text)
        self.assertEqual(save("edit", "🐇" * 100000, "note").status_code, 303)
        self.assertIn("🐇" * 100000, self.client.get(self.path).text)
        self.assertEqual(save("create", "x" * 20001, "address").status_code, 400)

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

    def test_people(self):
        self.register("people@example.invalid")
        saved, archive = self.path+"saved", self.path+"archive"
        self.submit("create", 400, kind="person", name="  ")
        self.submit("create", 400, kind="person", name="A", met_on="2026-02-30")
        self.submit("create", kind="person", name="Sam")
        self.assertIn("<h3>Sam</h3>", self.client.get(self.path).text)
        self.submit("edit", page=saved, name="Avery", kind="person", emoji="\U0001f469",
                    met_at="Lake Park", detail="Blue <hat>", met_on="2026-01-05", content="Plays chess")
        for q in ("avery", "PARK", "blue", "chess", "2026-01-05", "\U0001f469"):
            html = self.submit("search", 200, category="person", q=q)
            self.assertIn("<h3>Avery</h3>", html)
            self.assertIn("Blue &lt;hat&gt;", html)
        self.assertNotIn("<h3>Avery</h3>", self.submit("search", 200, category="note"))
        self.submit("archive", page=saved)
        self.submit("restore", page=archive)
        self.submit("delete", page=saved, confirm="yes")
        with platform.engine.connect() as conn:
            self.assertEqual(conn.exec_driver_sql("SELECT count(*) FROM saved_people").scalar(), 0)

    def test_person_retry_and_privacy(self):
        self.register("first@example.invalid")
        form = dict(self.rendered_fields(self.path, "create"), name="Kai", kind="person", detail="Marathon runner")
        for _ in range(2):
            self.assertEqual(self.client.post(self.path, data=form).status_code, 303)
        self.assertEqual(self.client.get(self.path).text.count("<h3>Kai</h3>"), 1)
        target = self.rendered_fields(self.path, "favorite")["id"]
        self.client = platform.app.test_client()
        self.register("second@example.invalid")
        self.assertNotIn("Marathon runner", self.submit("search", 200, q="Marathon"))
        self.assertEqual(self.post(self.path, action="edit", id=target, kind="person", name="Other").status_code,404)

    def test_faces_and_existing_prompts(self):
        self.register("faces@example.invalid")
        html = self.client.get(self.path).text
        self.assertNotIn('type="radio" name="emoji"', html)
        from modules.forgetful.routes import PERSON_EMOJIS
        faces = list(PERSON_EMOJIS)
        picker = html.split('id="person-faces"')[1].split('</dialog>')[0]
        self.assertEqual(len(faces), 20)
        self.assertEqual(picker.count("data-face="), 20)
        self.assertNotIn('<select name="emoji">', html)
        for index, face in enumerate(faces):
            self.assertIn(f'data-face="{face}"', picker)
            self.submit("create", name=face, kind="person", emoji=face)
            card = self.client.get(self.path).text.split('id="results"')[1]
            self.assertIn(f'people-faces.svg#face-{index}"', card)
        self.assertNotIn('data-face="bear"', picker)
        self.assertNotIn('AI prompt', html)
        self.submit("create", 400, name="Test", kind="person", emoji="unknown")
        for old in ("bear", "\u2615"):
            self.submit("create", 400, name="Test", kind="person", emoji=old)
        self.submit("create", name="Legacy", content="Original content", kind="note")
        with platform.engine.begin() as db:
            db.exec_driver_sql("UPDATE saved_items SET kind='prompt' WHERE name='Legacy'")
        notes = self.submit("search", 200, category="note")
        self.assertIn("Original content", notes)
        self.assertNotIn('value="prompt"', notes)
        self.assertNotIn(f"<h3>{faces[0]}</h3>", notes)
