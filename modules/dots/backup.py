"""Bounded, account-specific SQLite snapshots with signed restore previews."""
from contextlib import closing
import hashlib
import hmac
import json
import sqlite3
import time
import secrets
from modules.entry_time import moment

from flask import Blueprint, Response, abort, current_app, g, jsonify, render_template, request, session
from modules.storage import connect, lock

backups = Blueprint("backups", __name__)
LIMIT = 25000


def signature(data):
    key = current_app.secret_key.encode()
    return hmac.new(key, b"dots:"+str(g.uid).encode()+b":"+data, "sha256").hexdigest()


def snapshot(db):
    dots = db.execute("SELECT id,name,color,archived,NULLIF(c.items,'[]'),r.cents FROM dots LEFT JOIN dot_checklists c ON c.dot=dots.id LEFT JOIN dot_rates r ON r.dot=dots.id WHERE owner=? ORDER BY id LIMIT ?",
                      (g.uid,LIMIT+1)).fetchall()
    logs = db.execute("""SELECT e.dot,e.occurred,x.completed,x.duration,t.log_id,t.stopwatch,t.countdown,r.cents,r.earned
                      FROM events e LEFT JOIN dot_earnings r ON r.event=e.id LEFT JOIN dot_event_details x ON x.event=e.id
                      LEFT JOIN timer_dots t ON t.event=e.id JOIN dots d ON e.dot=d.id
                      WHERE d.owner=? ORDER BY e.id LIMIT ?""",(g.uid,LIMIT+1)).fetchall()
    if len(dots)>LIMIT or len(logs)>LIMIT:
        abort(413,"Backup exceeds the online restore limit.")
    return json.dumps([[list(row) for row in records] for records in (dots,logs)],
                      separators=(",",":"),ensure_ascii=False).encode()


@backups.get("/backup")
def backup():
    with closing(connect()) as db, db:
        lock(db)
        data = snapshot(db)
    return download(data)


def download(data):
    with closing(sqlite3.connect(":memory:")) as target:
        target.execute("CREATE TABLE rabbit_dot_v1(payload BLOB NOT NULL, signature TEXT NOT NULL)")
        target.execute("INSERT INTO rabbit_dot_v1 VALUES(?,?)",(data,signature(data)))
        target.commit()
        payload = target.serialize()
    if len(payload)>7500000:
        abort(413,"Backup exceeds the online restore limit.")
    return Response(payload, mimetype="application/vnd.sqlite3", headers={
        "Content-Disposition":"attachment; filename=rabbit-dot.sqlite"})


def read_snapshot(file):
    try:
        with closing(sqlite3.connect(":memory:")) as source:
            source.deserialize(file.read())
            source.execute("PRAGMA trusted_schema=OFF")
            source.execute("PRAGMA query_only=ON")
            source.setlimit(sqlite3.SQLITE_LIMIT_LENGTH,8000000)
            source.set_progress_handler(lambda: 1,50000)
            if not source.execute("""SELECT 1 FROM sqlite_master WHERE type='table'
                                  AND name='rabbit_dot_v1' AND sql LIKE 'CREATE TABLE %'""").fetchone():
                abort(400)
            data, stamp = source.execute("SELECT payload,signature FROM rabbit_dot_v1 LIMIT 1").fetchone()
            if not isinstance(data,bytes) or not hmac.compare_digest(signature(data),stamp):
                abort(400,"Use an unmodified backup from this account.")
            return data
    except (TypeError, ValueError,sqlite3.Error):
        abort(400,"Invalid RabbitDot backup.")


def preview_key(data, current):
    return signature(data + b":" + signature(current).encode() + g.user["zone"].encode())


@backups.post("/import/backup")
def before_import():
    preview = session.get("dots_preview")
    if not preview or preview != request.form.get("preview_token"):
        abort(400)
    with closing(connect()) as db, db:
        lock(db)
        current = snapshot(db)
    stamp = signature(current)
    if session.get("dots_preview_current") != stamp:
        return jsonify(error="Your data changed. Preview the file again."), 409
    response = download(current)
    token = signature((preview + stamp + str(time.time_ns())).encode())
    response.headers["X-Import-Backup"] = token
    session["dots_backup"] = [token, int(time.time())]
    return response


def day(stamp):
    return moment(stamp).date().isoformat()


def replace_dates(db, dots, logs, existing, matching):
    if matching:
        matching = set(matching)
        rows = db.execute("""SELECT e.id,e.occurred FROM events e JOIN dots d ON e.dot=d.id
                             WHERE d.owner=? LIMIT ?""",(g.uid,LIMIT+1)).fetchall()
        remove = [row[0] for row in rows if day(row[1]) in matching]
        for i in range(0,len(remove),500):
            batch = remove[i:i+500]
            marks = ",".join("?" for _ in batch)
            db.execute(f"DELETE FROM events WHERE id IN ({marks})",tuple(batch))
    ids = {row[0]:row[0] for row in existing}
    by_name = {row[1].casefold():row[0] for row in existing}
    for old,name,color,archived,*items in dots:
        if old in ids:
            continue
        key = name.casefold()
        if key not in by_name:
            by_name[key] = db.execute("""INSERT INTO dots(owner,name,color,archived)
                VALUES(?,?,?,?) RETURNING id""",(g.uid,name,color,archived)).fetchone()[0]
            if items and items[0]:
                db.execute("INSERT INTO dot_checklists(dot,items,checked,cycle) VALUES(?,?,'[]',?)",
                           (by_name[key],items[0],secrets.token_hex(16)))
            if len(items)>1 and items[1] is not None:
                db.execute("INSERT INTO dot_rates(dot,cents) VALUES(?,?)",(by_name[key],items[1]))
        ids[old] = by_name[key]
    for old,stamp,*detail in logs:
        event = db.execute("INSERT INTO events(dot,occurred,receipt) VALUES(?,?,?) RETURNING id",
                           (ids[old],stamp,secrets.token_hex(24))).fetchone()[0]
        if detail and detail[0] is not None:
            db.execute("INSERT INTO dot_event_details(event,completed,duration) VALUES(?,?,?)",
                       (event,*detail[:2]))
            if len(detail)>=7 and detail[5] is not None:
                db.execute("INSERT INTO dot_earnings(event,cents,earned) VALUES(?,?,?)",
                           (event,*detail[5:7]))
        # Older signed snapshots lack links. Never recreate removed timers.
        for field,table,key in zip(("log_id","stopwatch","countdown"),
                                   ("logs","timer_sessions","countdowns"),detail[2:]):
            if key is not None:
                db.execute(f"""INSERT INTO timer_dots(event,{field})
                    SELECT ?,id FROM {table} WHERE owner_id=? AND id=?""",(event,g.uid,key))
                break


@backups.route("/import", methods=["GET","POST"])
def restore():
    if request.method == "GET":
        return render_template("dots/profile_import.html", mode="Import Database")
    data = read_snapshot(request.files["snapshot"])
    dots, logs = json.loads(data)
    incoming = {day(row[1]) for row in logs}
    with closing(connect()) as db, db:
        lock(db)
        current = snapshot(db)
        existing, entries = json.loads(current)
        matching = sorted(incoming.intersection(day(row[1]) for row in entries))
        preview = preview_key(data, current)
        if request.form.get("action") != "import":
            session.pop("dots_backup", None)
            session["dots_preview"] = preview
            session["dots_preview_current"] = signature(current)
            return jsonify(preview_token=preview, dots=len(dots), logs=len(logs),
                           dates=matching[:30], date_count=len(matching), zone=g.user["zone"],
                           replaced_logs=sum(day(row[1]) in incoming for row in entries))
        if session.get("dots_preview") != preview or request.form.get("preview_token") != preview:
            return jsonify(error="Your data changed. Preview the file again."), 409
        if matching:
            token, ts = session.get("dots_backup", ["", 0])
            if (not token or time.time()-ts > 900 or request.form.get("backup_token") != token
                    or request.form.get("replace_confirmed") != "1"):
                return jsonify(error="Download a fresh backup and confirm replacement."), 409
        replace_dates(db, dots, logs, existing, matching)
        snapshot(db)
    for key in ("dots_preview", "dots_preview_current", "dots_backup"):
        session.pop(key, None)
    return jsonify(location="/dots/journal")
