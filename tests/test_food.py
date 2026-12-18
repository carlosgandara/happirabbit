from unittest.mock import patch
import re
from support import (Case, app, db, User, TERMS_VERSION, PRIVACY_VERSION, PW,
                     diag, Activity, AdminGrant, Failure)


class Food(Case):
    def test_food_fluids(self):
        self.register("water@example.invalid")
        path = "/food/"
        form = dict(self.rendered_fields(path+"foods", "create"), name="Water")
        for amount in ["-1", "0.0001"]:
            self.assertEqual(self.client.post(path+"foods", data=dict(form, fluid_ml=amount)).status_code, 400)
        self.assertEqual(self.client.post(path+"foods", data=dict(form, fluid_ml=".355")).status_code, 303)
        for total in [b"0.355 L", b"0.71 L"]:
            tap = self.rendered_fields(path, "log")
            self.assertEqual(self.client.post(path, data=tap).status_code, 303)
            self.assertIn(total, self.client.get(path+"journal").data)
        self.assertIn(b'value="0.355"', self.client.get("/food/foods").data)
        for page in ["journal", "patterns"]:
            self.assertIn(b"0.71 L", self.client.get(path + page).data)

    def test_food_journal_totals(self):
        self.register("meal@example.invalid")
        path = "/food/"
        form = self.rendered_fields(path+"foods", "create")
        self.client.post(path+"foods", data=dict(form, name="Meal", calories="320", protein="15", carbs="32", fat="8"))
        for _ in range(2):
            self.client.post(path, data=self.rendered_fields(path, "log"))
        weekly, daily = self.client.get(path+"journal").text.split("<h2>Daily totals</h2>")
        for period in (weekly, daily):
            for value in ("640", "30 g", "64 g", "16 g"):
                self.assertIn("<strong>"+value+"</strong>", period)

    def test_food_history(self):
        self.register("food@example.invalid")
        path = "/food/"
        self.assertIn(b"Add food", self.client.get(path+"foods").data)
        self.assertNotIn(b'food-new', self.client.get(path).data)
        create = self.rendered_fields(path+"foods", "create")
        coffee = dict(create, name="Coffee", calories="120", protein="2.5", price="5.50")
        self.assertEqual(self.client.post(path+"foods",data=dict(coffee,price="-1")).status_code,400)
        self.assertEqual(self.client.post(path+"foods",data=coffee).status_code,303)
        tap = self.rendered_fields(path, "log")
        self.assertEqual(self.client.post(path,data=dict(tap,csrf_token="bad")).status_code,400)
        for _ in range(2):
            self.assertEqual(self.client.post(path,data=tap).status_code,303)
        dashboard = self.client.get(path).data
        self.assertIn(b"Coffee logged",dashboard)
        self.assertEqual(dashboard.count(b'aria-label="Log Coffee"'),1)
        for duplicate in (b"food-entry", b"food-stats", b"food-new", b'value="create"'):
            self.assertNotIn(duplicate, dashboard)
        self.assertEqual(self.client.post(path,data=coffee).status_code,400)
        journal = self.client.get("/food/journal").data
        self.assertEqual(journal.count(b'class="food-entry"'),1)
        self.assertIn(b"$5.50",journal)
        edit = self.rendered_fields("/food/foods","edit")
        self.assertEqual(self.client.post("/food/foods",data=dict(edit,name="Coffee",price="0")).status_code,303)
        self.assertIn(b"$0.00",self.client.get(path).data)
        self.assertIn(b"$5.50",self.client.get("/food/patterns").data)
        second = self.rendered_fields(path, "log")
        self.client.post(path,data=second)
        undo = self.rendered_fields(path,"undo")
        self.assertEqual(self.client.post(path,data=undo).status_code,303)
        entry = self.rendered_fields(path+"journal","edit")
        when = re.search(r'name="when" required value="([^"]+)"',self.client.get(path+"journal").text)[1]
        self.assertEqual(self.client.post(path+"journal",data=dict(entry,quantity=2,price="3.25",when=when)).status_code,303)
        self.assertIn(b"$6.50",self.client.get("/food/journal").data)
        self.assertEqual(self.client.post("/food/foods",data=dict(self.rendered_fields("/food/foods","delete"),confirm="yes")).status_code,303)
        self.assertIn(b"$6.50",self.client.get("/food/journal").data)
        self.assertEqual(self.client.post(path+"journal",data=self.rendered_fields(path+"journal","delete")).status_code,303)
        self.assertNotIn(b"$6.50",self.client.get("/food/journal").data)

    def test_food_isolation(self):
        self.register("other-food@example.invalid")
        path = "/food/"
        self.client.post(path+"foods",data=dict(self.rendered_fields(path+"foods","create"),name="Toast"))
        tap = self.rendered_fields(path,"log")
        self.client.post(path,data=tap)
        self.assertNotIn(b"Spent",self.client.get(path).data)
        entry = self.rendered_fields(path+"journal","delete")
        self.client=app.test_client()
        self.register("separate-food@example.invalid")
        self.assertNotIn(b"Toast", self.client.get(path).data)
        for path,action in [("/food/",tap),("/food/journal",entry)]:
            self.assertEqual(self.post(path,**{k:v for k,v in action.items() if k!="csrf_token"}).status_code,404)
