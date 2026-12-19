"""Bounded, account-specific SQLite snapshots with signed restore previews."""
from contextlib import closing
import hashlib
import hmac
import json
import sqlite3
import time

from flask import Blueprint, Response, abort, current_app, g, jsonify, render_template, request, session
from modules.storage import connect, lock

backups = Blueprint("backups", __name__)
LIMIT = 25000


def signature(data):
    key = current_app.secret_key.encode()
    return hmac.new(key, b"weekly:"+str(g.uid).encode()+b":"+data, "sha256").hexdigest()


def snapshot(db):
    goals = db.execute("""SELECT g.id,g.name,g.unit,g.target,g.start,g.repeats,g.until_day,
                    g.archived,g.color,g.position,s.weekdays,p.actions FROM goals g LEFT JOIN goal_plans p ON p.goal=g.id
                    LEFT JOIN schedules s ON s.goal=g.id WHERE g.owner=? ORDER BY g.id LIMIT ?""",
                    (g.uid,LIMIT+1)).fetchall()
    logs = db.execute("""SELECT l.goal,l.day,l.amount,l.performed_day,p.actions FROM weekly_logs l LEFT JOIN weekly_log_plans p ON p.entry=l.id
                    JOIN goals g ON l.goal=g.id WHERE g.owner=? ORDER BY l.id LIMIT ?""",
                    (g.uid,LIMIT+1)).fetchall()
    if len(goals)>LIMIT or len(logs)>LIMIT:
        abort(413,"Backup exceeds the online restore limit.")
    return json.dumps([[list(row) for row in records] for records in (goals,logs)],
                      separators=(",",":"),ensure_ascii=False).encode()


@backups.get("/backup")
def backup():
    with closing(connect()) as db, db:
        lock(db)
        data = snapshot(db)
    return download(data)


def download(data):
    with closing(sqlite3.connect(":memory:")) as target:
        target.execute("CREATE TABLE weekly_rabbit_v1(payload BLOB NOT NULL, signature TEXT NOT NULL)")
        target.execute("INSERT INTO weekly_rabbit_v1 VALUES(?,?)",(data,signature(data)))
        target.commit()
        payload = target.serialize()
    if len(payload)>7500000:
        abort(413,"Backup exceeds the online restore limit.")
    return Response(payload, mimetype="application/vnd.sqlite3", headers={
        "Content-Disposition":"attachment; filename=weekly-rabbit.sqlite"})


def read_snapshot(file):
    try:
        with closing(sqlite3.connect(":memory:")) as source:
            source.deserialize(file.read())
            source.execute("PRAGMA trusted_schema=OFF")
            source.execute("PRAGMA query_only=ON")
            source.setlimit(sqlite3.SQLITE_LIMIT_LENGTH,8000000)
            source.set_progress_handler(lambda: 1,50000)
            if not source.execute("""SELECT 1 FROM sqlite_master WHERE type='table'
                                  AND name='weekly_rabbit_v1' AND sql LIKE 'CREATE TABLE %'""").fetchone():
                abort(400)
            data, stamp = source.execute("SELECT payload,signature FROM weekly_rabbit_v1 LIMIT 1").fetchone()
            if not isinstance(data,bytes) or not hmac.compare_digest(signature(data),stamp):
                abort(400,"Use an unmodified backup from this account.")
            return data
    except (TypeError, ValueError,sqlite3.Error):
        abort(400,"Invalid Weekly Rabbit backup.")


def preview_key(data, current):
    return signature(data + b":" + signature(current).encode())


@backups.post("/import/backup")
def before_import():
    preview = session.get("weekly_preview")
    if not preview or preview != request.form.get("preview_token"):
        abort(400)
    with closing(connect()) as db, db:
        lock(db)
        current = snapshot(db)
    stamp = signature(current)
    if session.get("weekly_preview_current") != stamp:
        return jsonify(error="Your data changed. Preview the file again."), 409
    response = download(current)
    token = signature((preview + stamp + str(time.time_ns())).encode())
    response.headers["X-Import-Backup"] = token
    session["weekly_backup"] = [token, int(time.time())]
    return response


def version_conflict(goals, logs, existing):
    # A recurring goal edit ends one version and moves later logs to a new ID.
    # Never put them back on a version hidden from that week's dashboard.
    def cutoffs(rows):
        return {row[0]: row[6] or row[7] or "9999-12-31" for row in rows}

    previous, current = cutoffs(goals), cutoffs(existing)
    return any(key in current and current[key] <= day < previous[key]
               for key, day, *_ in logs)


def replace_dates(db, goals, logs, existing, dates):
    for i in range(0, len(dates), 500):
        batch = dates[i:i+500]
        marks = ",".join("?" for _ in batch)
        db.execute(f"""DELETE FROM weekly_logs WHERE goal IN (SELECT id FROM goals WHERE owner=?)
                       AND day IN ({marks})""", (g.uid, *batch))
    ids = {}
    remaining = {row[0]: row for row in existing}
    from collections import defaultdict
    matches = defaultdict(list)
    for row in existing:
        matches[tuple(row[1:])].append(row[0])
    for old, *values, days, plan in goals:
        if old in remaining:
            ids[old] = old
            remaining.pop(old)
    for old, *values, days, plan in goals:
        if old in ids:
            continue
        candidates = matches[(*values, days, plan)]
        while candidates and candidates[-1] not in remaining:
            candidates.pop()
        if candidates:
            ids[old] = candidates.pop()
            remaining.pop(ids[old])
            continue
        new = db.execute("""INSERT INTO goals(owner,name,unit,target,start,repeats,until_day,
                       archived,color,position) VALUES(?,?,?,?,?,?,?,?,?,?) RETURNING id""",
                       (g.uid,*values)).fetchone()[0]
        ids[old] = new
        if plan:
            db.execute("INSERT INTO goal_plans VALUES(?,?)", (new,plan))
        if days:
            db.execute("INSERT INTO schedules VALUES(?,?)",(new,days))
    for old,*values,helped in logs:
        entry = db.execute("INSERT INTO weekly_logs(goal,day,amount,performed_day) VALUES(?,?,?,?) RETURNING id",
                           (ids[old],*values)).fetchone()[0]
        if helped:
            db.execute("INSERT INTO weekly_log_plans VALUES(?,?)", (entry,helped))


@backups.route("/import", methods=["GET","POST"])
def restore():
    if request.method == "GET":
        return render_template("weekly/profile_import.html", mode="Import Database")
    data = read_snapshot(request.files["snapshot"])
    goals, logs = json.loads(data)
    # Signed snapshots before migration 009 omit the final plan column.
    for rows, width in ((goals, 11), (logs, 4)):
        for row in rows:
            if len(row) == width:
                row.append(None)
    incoming = {row[1] for row in logs}
    with closing(connect()) as db, db:
        lock(db)
        current = snapshot(db)
        existing, entries = json.loads(current)
        if version_conflict(goals, logs, existing):
            return jsonify(error="A goal changed or was archived after this backup. "
                                 "Use a backup with the current goal versions. Nothing was replaced."), 409
        matching = sorted(incoming.intersection(row[1] for row in entries))
        preview = preview_key(data, current)
        if request.form.get("action") != "import":
            session.pop("weekly_backup", None)
            session["weekly_preview"] = preview
            session["weekly_preview_current"] = signature(current)
            return jsonify(preview_token=preview, goals=len(goals), logs=len(logs),
                           dates=matching[:30], date_count=len(matching), zone=g.user["zone"],
                           replaced_logs=sum(row[1] in incoming for row in entries))
        if session.get("weekly_preview") != preview or request.form.get("preview_token") != preview:
            return jsonify(error="Your data changed. Preview the file again."), 409
        if matching:
            token, ts = session.get("weekly_backup", ["", 0])
            if (not token or time.time()-ts > 900 or request.form.get("backup_token") != token
                    or request.form.get("replace_confirmed") != "1"):
                return jsonify(error="Download a fresh backup and confirm replacement."), 409
        replace_dates(db, goals, logs, existing, matching)
        snapshot(db)
    for key in ("weekly_preview", "weekly_preview_current", "weekly_backup"):
        session.pop(key, None)
    return jsonify(location="/weekly/journal")
