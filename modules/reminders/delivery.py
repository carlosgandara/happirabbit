"""Process due schedules in bounded batches. Claim before contacting Brevo."""
from contextlib import closing
import json
from urllib.error import HTTPError
from uuid import uuid5, NAMESPACE_URL
from threading import Event, Thread
from urllib.request import Request, urlopen
from flask import current_app
from modules.storage import connect, Postgres
from .manage import clock, finish, following

# Resume reminder email by setting this to True. Account email is independent.
REMINDER_EMAIL = False


def send(row):
    cfg=current_app.config
    occurrence = f"{cfg['BASE_URL']}/reminders/{row['owner']}/{row['id']}/{row['revision']}/{row['due']}"
    payload={"headers":{"idempotencyKey":str(uuid5(NAMESPACE_URL, occurrence))},"sender":{"email":cfg["EMAIL_FROM"],"name":"Rabbit Reminder"},
             "to":[{"email":row["email"]}],"subject":"Reminder: "+row["name"],
             "textContent":row["name"]+"\n\nDone, snooze or skip here:\n"+cfg["BASE_URL"]+"/reminders/"}
    req=Request("https://api.brevo.com/v3/smtp/email",data=json.dumps(payload).encode(),
                headers={"api-key":cfg["BREVO_API_KEY"],"Content-Type":"application/json"})
    try:
        with urlopen(req,timeout=10) as response:
            if response.status!=201:
                raise RuntimeError("Mail provider did not accept reminder")
    except HTTPError as error:
        # A prior attempt may have been accepted just before the worker stopped.
        with error:
            if error.code == 400 and json.loads(error.read(4096)).get("code") == "duplicate_parameter":
                return
        raise

def poll():
    now=clock()
    claim_until=now+300000
    with closing(connect()) as db, db:
        if not isinstance(db,Postgres):
            db.execute("BEGIN IMMEDIATE")
        sql="""SELECT r.*,u.email FROM reminders r JOIN users u ON r.owner=u.id
               WHERE r.state='active' AND u.verified AND r.due<=? AND r.retry<=?
               ORDER BY r.due,r.id LIMIT 25"""
        if isinstance(db,Postgres):
            sql+=" FOR UPDATE OF r SKIP LOCKED"
        rows=db.execute(sql,(now,now)).fetchall()
        pending=[]
        for r in rows:
            tomorrow=following(r,r["scheduled"])
            expiry=min(r["due"]+86400000,tomorrow or r["due"]+86400000)
            if now>=expiry:
                finish(db,r,"Missed",now)
            elif not REMINDER_EMAIL or r["notified"] or not current_app.config["MAIL_ENABLED"]:
                db.execute("UPDATE reminders SET retry=? WHERE id=?", (expiry,r["id"]))
            else:
                db.execute("UPDATE reminders SET retry=? WHERE id=?",(claim_until,r["id"]))
                pending.append(dict(r,expiry=expiry))
    for row in pending:
        with closing(connect()) as db, db:
            # Skip expired claims and protect the send against another worker taking over.
            sql = """SELECT id FROM reminders WHERE id=? AND revision=? AND retry=?
                     AND state='active' AND notified=0"""
            if isinstance(db,Postgres):
                sql += " FOR UPDATE SKIP LOCKED"
            else:
                db.execute("BEGIN IMMEDIATE")
            claim = (row["id"],row["revision"],claim_until)
            if clock() >= claim_until or not db.execute(sql,claim).fetchone():
                continue
            try:
                send(row)
            except Exception as error:
                current_app.logger.warning("Reminder delivery failed (%s, %s)",type(error).__name__,getattr(error,"code","unknown"))
                continue
            db.execute("UPDATE reminders SET notified=1,retry=? WHERE id=? AND revision=? AND retry=?",
                       (row["expiry"],*claim))
    return len(rows)

def next_delay():
    with closing(connect()) as db, db:
        row = db.execute("""SELECT CASE WHEN r.retry>r.due THEN r.retry ELSE r.due END AS deadline
                            FROM reminders r JOIN users u ON r.owner=u.id
                            WHERE r.state='active' AND u.verified ORDER BY deadline LIMIT 1""").fetchone()
    return None if row is None else max(0, (row[0]-clock())/1000)


def wake(app):
    event = app.extensions.get("reminder_wake")
    if event is not None:
        event.set()


def start(app):
    # Every writer schedules its own changes. Database claims arbitrate shared deadlines.
    if "reminder_wake" in app.extensions:
        return
    changed = app.extensions["reminder_wake"] = Event()

    def run():
        with app.app_context():
            retry = 15
            while True:
                # Changes during the query or delivery keep the event set.
                changed.clear()
                try:
                    delay = next_delay()
                    if delay == 0:
                        if poll():
                            retry = 15
                            continue
                        # Another instance holds the due rows. Avoid a tight retry loop.
                        delay = 1
                    retry = 15
                except Exception as error:
                    app.logger.error("Reminder scheduling failed (%s)", type(error).__name__)
                    delay = retry
                    retry = min(900, retry * 2)
                changed.wait(delay)
    Thread(target=run, daemon=True, name="reminder-delivery").start()
