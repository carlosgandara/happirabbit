from datetime import UTC,datetime,timedelta
from io import BytesIO
from support import Case,app,db
from models import Log


class Restore(Case):
    def upload(self,path,data,**fields):
        return self.post(path,snapshot=(BytesIO(data),"backup.sqlite"),**fields)

    def test_tracker_roundtrip_requires_fresh_confirmation(self):
        self.register(self.email)
        self.assertEqual(self.json_post("/log",color="blue",duration=65).status_code,200)
        original=self.client.get("/export-database").data
        self.assertNotIn(self.email.encode(),original)
        self.assertNotIn(b"password_hash",original)
        path="/profile/import"
        self.assertEqual(self.upload(path,b"broken").status_code,400)
        token=self.upload(path,original,tz="UTC").json["preview_token"]
        details=dict(action="import",preview_token=token,replace_confirmed="1")
        self.assertEqual(self.upload(path,original,**details).status_code,400)
        backup=self.post(path+"/backup",preview_token=token)
        details["backup_token"]=backup.headers["X-Import-Backup"]
        self.assertEqual(self.upload(path,original,**details).status_code,200)
        with app.app_context():
            self.assertEqual(Log.query.one().duration,65)
        preview=self.upload(path,original).json
        self.json_post("/start",color="green")
        self.assertEqual(self.upload(path,original,action="import",preview_token=preview["preview_token"]).status_code,409)

    def test_signed_module_backups_and_cross_account_rejection(self):
        self.register(self.email)
        when=(datetime.now(UTC)+timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
        modules=[
            ("weekly","week",dict(unit="count",target=10),"log"),
            ("dots","dots",dict(color="#99e1c6"),"log"),
            ("reminders","reminders",dict(when=when,cadence="never"),"done")]
        snapshots={}
        for name,manage,fields,action in modules:
            base="/"+name+"/"
            form=self.rendered_fields(base+manage,"create")
            self.assertEqual(self.client.post(base+manage,data={**form,"name":"Example",**fields}).status_code,303)
            log=self.rendered_fields(base,action)
            self.assertEqual(self.client.post(base,data=dict(log,amount="1")).status_code,303)
            payload=self.client.get(base+"backup").data
            path=base+"import"
            snapshots[path]=payload
            self.assertEqual(self.upload(path,b"broken").status_code,400)
            preview=self.upload(path,payload).json
            self.assertEqual(preview["logs"],1)
            token=preview["preview_token"]
            action_fields=dict(action="import",preview_token=token,replace_confirmed="1")
            self.assertEqual(self.upload(path,payload,**action_fields).status_code,409)
            backup=self.post(path+"/backup",preview_token=token)
            action_fields["backup_token"]=backup.headers["X-Import-Backup"]
            self.assertEqual(self.upload(path,payload,**action_fields).status_code,200)
            self.assertEqual(self.upload(path,payload,**action_fields).status_code,409)
            self.assertEqual(self.upload(path,self.client.get(base+"backup").data).json["logs"],1)
        self.client=app.test_client()
        self.register("other-backups@example.invalid")
        for path,payload in snapshots.items():
            self.assertEqual(self.upload(path,payload).status_code,400,path)

    def test_restore_timer_link(self):
        self.register(self.email)
        form=self.rendered_fields("/dots/dots","create")
        self.client.post("/dots/dots",data=dict(form,name="Closet",color="#99e1c6"))
        self.json_post("/start",color="blue")
        self.client.post("/dots/",data=self.rendered_fields("/dots/","log"))
        self.json_post("/stop",color="blue")
        path="/dots/import"
        data=self.client.get("/dots/backup").data
        token=self.upload(path,data).json["preview_token"]
        backup=self.post(path+"/backup",preview_token=token)
        self.assertEqual(self.upload(path,data,action="import",preview_token=token,
            replace_confirmed="1",backup_token=backup.headers["X-Import-Backup"]).status_code,200)
        self.assertIn("Closet",self.client.get("/insights/?tz=UTC").text)
