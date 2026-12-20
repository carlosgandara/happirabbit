"""Reusable per-dot lists. A stopped session stays pending until Finish."""
import json
import secrets
import re
from decimal import Decimal
from datetime import UTC
from flask import abort, g, request, session
from models import db as orm, Countdown, TimerSession
from modules.storage import Postgres, lock
from modules.timer.routes import finish_timer


def items_from_form():
    values = [v.strip() for v in request.form.getlist("item") if v.strip()]
    if len(values)>100 or any(len(v)>120 or chr(0) in v for v in values):
        abort(400,"Use up to 100 checklist items of 120 characters each.")
    return list(dict.fromkeys(values))


def hourly_rate(value):
    if not re.fullmatch(r"[0-9]{1,6}(?:[.][0-9]{1,2})?", value):
        abort(400,"Enter an hourly rate from $0 to $999,999.99 with up to two decimal places.")
    return int(Decimal(value)*100)


def configure(db, dot, creating=False):
    if "rate" in request.form:
        value = request.form["rate"].strip()
        cents = hourly_rate(value) if value else None
        pending = db.execute("""SELECT r.cents FROM dot_checklists c LEFT JOIN dot_rates r ON r.dot=c.dot
                                WHERE c.dot=? AND c.stopped IS NOT NULL""",(dot,)).fetchone()
        if pending and pending["cents"] != cents:
            abort(409,"Finish the stopped session before changing the default rate.")
        if cents is None:
            db.execute("DELETE FROM dot_rates WHERE dot=?",(dot,))
        else:
            db.execute("""INSERT INTO dot_rates(dot,cents) VALUES(?,?)
                          ON CONFLICT(dot) DO UPDATE SET cents=excluded.cents""",(dot,cents))
    items = items_from_form()
    if not creating:
        if "item" not in request.form:
            return
        old = db.execute("SELECT * FROM dot_checklists WHERE dot=?", (dot,)).fetchone()
        if old and old["stopped"] is not None and items != json.loads(old["items"]):
            abort(409,"Finish the pending checklist before changing its items.")
        if old:
            if items == json.loads(old["items"]):
                return
            keep = [v for v in json.loads(old["checked"]) if v in items]
            db.execute("DELETE FROM dot_checklists WHERE dot=?", (dot,))
        else:
            keep = []
    else:
        keep = []
    if items:
        db.execute("INSERT INTO dot_checklists(dot,items,checked,cycle) VALUES(?,?,?,?)",
                   (dot,json.dumps(items),json.dumps(keep),secrets.token_hex(16)))


def details(db, event, checked, duration):
    db.execute("INSERT INTO dot_event_details(event,completed,duration) VALUES(?,?,?)",
               (event,json.dumps(checked),duration))


def tap(now):
    # Both journals use this same transaction and user lock.
    db = Postgres(orm.session.connection().connection)
    lock(db)
    dot = request.form.get("id",type=int)
    receipt = request.form.get("entry_id","")
    if len(receipt)!=32 or any(c not in "0123456789abcdef" for c in receipt):
        abort(400)
    row = db.execute("""SELECT d.name,c.cycle,c.stopped,l.stopwatch,l.countdown
        FROM dots d LEFT JOIN dot_checklists c ON c.dot=d.id
        LEFT JOIN dot_timer_links l ON l.dot=d.id
        WHERE d.id=? AND d.owner=? AND d.archived=0""",(dot,g.uid)).fetchone()
    if not row:
        abort(404)
    stamp = int(now.timestamp()*1000)
    duration = None
    log = None
    if row["stopwatch"] or row["countdown"]:
        if db.execute("SELECT 1 FROM events WHERE receipt=?", (f"{g.uid}:{receipt}",)).fetchone():
            return None
        model = TimerSession if row["stopwatch"] else Countdown
        timer = model.query.filter_by(id=row["stopwatch"] or row["countdown"],owner_id=g.uid).first()
        if not timer:
            abort(409,"Refresh RabbitDot and try again.")
        log = finish_timer(timer,now.astimezone(UTC).replace(tzinfo=None))
        if not log:
            abort(409,"Another activity already covers this time.")
        duration = log.duration
        stamp = int(log.timestamp.replace(tzinfo=UTC).timestamp()*1000)
        orm.session.flush()
    return complete_dot(db,dot,row,receipt,stamp,duration,log.id if log else None)


def stopped_from_timer(timer, log):
    # Read the link before flushing the timer deletion, which cascades to the link.
    db = Postgres(orm.session.connection().connection)
    field = "stopwatch" if isinstance(timer,TimerSession) else "countdown"
    row = db.execute(f"""SELECT d.id,d.name,c.cycle FROM dot_timer_links l
        JOIN dots d ON l.dot=d.id LEFT JOIN dot_checklists c ON c.dot=d.id
        WHERE l.{field}=? AND d.owner=? AND d.archived=0""",(timer.id,g.user_id)).fetchone()
    if row:
        stamp = int(log.timestamp.replace(tzinfo=UTC).timestamp()*1000)
        return complete_dot(db,row["id"],row,secrets.token_hex(16),stamp,log.duration,log.id)


def complete_dot(db,dot,row,receipt,stamp,duration,log_id):
    # Rate-only sessions use the same pending state until Finish.
    if duration is not None and not row["cycle"] and db.execute(
            "SELECT 1 FROM dot_rates WHERE dot=?", (dot,)).fetchone():
        db.execute("INSERT INTO dot_checklists(dot,items,checked,cycle) VALUES(?,'[]','[]',?)",
                   (dot,receipt))
    elif not row["cycle"]:
        record(db,dot,row["name"],receipt,stamp,[],duration,log_id)
        return None
    if duration is not None:
        db.execute("UPDATE dot_checklists SET stopped=?,duration=?,cycle=? WHERE dot=?",
                   (stamp,duration,receipt,dot))
        db.execute("INSERT INTO timer_dots(pending,log_id) VALUES(?,?)",(dot,log_id))
    return dot


def record(db,dot,name,key,stamp,checked,duration,log_id=None):
    event = db.execute("""INSERT INTO events(dot,occurred,receipt) VALUES(?,?,?)
        ON CONFLICT(receipt) DO NOTHING RETURNING id""",(dot,stamp,f"{g.user_id}:{key}")).fetchone()
    if event:
        if checked or duration is not None:
            details(db,event[0],checked,duration)
        if log_id is not None:
            db.execute("INSERT INTO timer_dots(event,log_id) VALUES(?,?)",(event[0],log_id))
        elif duration is not None:
            db.execute("UPDATE timer_dots SET pending=NULL,event=? WHERE pending=?",(event[0],dot))
        else:
            # Only a live timer can collect a normal dot. Never infer links from history.
            db.execute("""INSERT INTO timer_dots(event,stopwatch,countdown)
                SELECT ?,id,NULL::integer FROM timer_sessions WHERE owner_id=?
                UNION ALL SELECT ?,NULL::integer,id FROM countdowns
                WHERE owner_id=? AND end_time > (CURRENT_TIMESTAMP AT TIME ZONE 'UTC')""",
                (event[0],g.user_id,event[0],g.user_id))
        session["dots_notice"] = [event[0],name,stamp]
    return event


def current(db,dot):
    row = db.execute("""SELECT c.*,d.name,r.cents FROM dot_checklists c JOIN dots d ON d.id=c.dot
        LEFT JOIN dot_rates r ON r.dot=c.dot AND c.stopped IS NOT NULL
        WHERE d.owner=? AND d.archived=0 AND c.dot=?""",(g.uid,dot)).fetchone()
    if not row:
        abort(404)
    return dict(row,items=json.loads(row["items"]),checked=json.loads(row["checked"]))


def update(db,now,finish):
    row = current(db,request.form.get("id",type=int))
    if row["cycle"] != request.form.get("cycle"):
        abort(409,"This checklist changed. Reopen the dot.")
    selected = set(request.form.getlist("checked"))
    if not selected.issubset(row["items"]):
        abort(400)
    checked = [item for item in row["items"] if item in selected]
    if not finish:
        db.execute("UPDATE dot_checklists SET checked=? WHERE dot=?",(json.dumps(checked),row["dot"]))
        return
    stamp = row["stopped"] or int(now.timestamp()*1000)
    cents = hourly_rate(request.form.get("rate","").strip()) if row["cents"] is not None else None
    event = record(db,row["dot"],row["name"],row["cycle"],stamp,checked,row["duration"])
    if not event:
        abort(409)
    if cents is not None:
        earned = (row["duration"] * cents + 1800) // 3600
        db.execute("INSERT INTO dot_earnings(event,cents,earned) VALUES(?,?,?)",(event[0],cents,earned))
    if not row["items"]:
        db.execute("DELETE FROM dot_checklists WHERE dot=?",(row["dot"],))
        return
    db.execute("""UPDATE dot_checklists SET checked='[]',cycle=?,stopped=NULL,duration=NULL
                  WHERE dot=?""",(secrets.token_hex(16),row["dot"]))


def elapsed(seconds):
    hours, rest = divmod(seconds,3600)
    minutes, seconds = divmod(rest,60)
    return " ".join(f"{n} {unit}" for n,unit in ((hours,"hr"),(minutes,"min"),(seconds,"sec")) if n) or "0 sec"
