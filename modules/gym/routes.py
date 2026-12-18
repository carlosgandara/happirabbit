"""A row is one set. Weights, minutes and miles use integer hundredths."""
from collections import defaultdict
from contextlib import closing
from datetime import datetime, timedelta
from decimal import Decimal
import re

from flask import Blueprint, abort, g, redirect, render_template, request, session, url_for
from modules.entry_time import midnight, moment, selected_week
from modules.storage import connect, lock

bp = Blueprint("gym", __name__, url_prefix="/gym")
KINDS = dict(weight="Weight + reps", reps="Reps", minutes="Minutes", miles="Miles")


@bp.app_template_filter("gym_value")
def display(value):
    return f"{Decimal(value)/100:,.2f}".rstrip("0").rstrip(".")


def number(key, maximum, decimal=False):
    raw = request.form.get(key, "").strip()
    pattern = r"(?:[0-9]{1,6}(?:\.[0-9]{1,2})?|\.[0-9]{1,2})" if decimal else r"[0-9]{1,6}"
    if not re.fullmatch(pattern, raw) or not 0 < Decimal(raw) <= maximum:
        abort(400, "Check the value for " + key + ".")
    return int(Decimal(raw) * (100 if decimal else 1))


def measurements(kind):
    if kind in ("minutes", "miles"):
        return number(kind, 99999, True), None
    weight = None
    if kind == "weight" and request.form.get("weight", "").strip():
        weight = number("weight", 99999, True)
    return number("reps", 99999), weight


def log(db, item, now):
    token = request.form.get("entry_id", "")
    if not re.fullmatch("[a-f0-9]{32}", token):
        abort(400)
    row = db.execute("SELECT * FROM gym_exercises WHERE owner=? AND id=? AND archived=0",
                     (g.uid, item)).fetchone()
    if not row:
        abort(404)
    if db.execute("SELECT 1 FROM gym_sets WHERE owner=? AND batch=?", (g.uid, token)).fetchone():
        return
    amount, weight = measurements(row["kind"])
    count = number("sets", 100) if row["kind"] in ("weight", "reps") else 1
    values = (g.uid, item, row["name"], row["kind"], int(now.timestamp()*1000), token, amount, weight)
    # One transaction and one insert for the entire submission.
    db.execute("""INSERT INTO gym_sets(owner,exercise,name,kind,occurred,batch,amount,weight,position)
                  VALUES """ + ",".join(["(?,?,?,?,?,?,?,?,?)"] * count),
               tuple(v for pos in range(count) for v in (*values, pos)))
    session["gym_notice"] = token


def write(db, page, now):
    action = request.form.get("action")
    item = request.form.get("id", type=int)
    key = (g.uid, item)
    if page == "exercises" and action in ("create", "rename"):
        name = request.form.get("name", "").strip()
        if not 1 <= len(name) <= 60 or "\0" in name:
            abort(400, "Enter an exercise name.")
        if action == "create":
            kind = request.form.get("kind")
            if kind not in KINDS:
                abort(400)
            db.execute("INSERT INTO gym_exercises(owner,name,kind) VALUES(?,?,?)", (g.uid, name, kind))
            return
        result = db.execute("UPDATE gym_exercises SET name=? WHERE owner=? AND id=?", (name, *key))
    elif page == "exercises" and action in ("archive", "restore"):
        result = db.execute("UPDATE gym_exercises SET archived=? WHERE owner=? AND id=?",
                            (int(action == "archive"), *key))
    elif page == "exercises" and action == "delete":
        if request.form.get("confirm") != "yes":
            abort(400)
        # Retain set snapshots for journal and personal records.
        result = db.execute("DELETE FROM gym_exercises WHERE owner=? AND id=?", key)
    elif page == "home" and action == "log":
        return log(db, item, now)
    elif page == "home" and action == "undo":
        token = request.form.get("batch")
        if not token or session.get("gym_undo") != token:
            abort(400, "Undo expired. Edit the set in Journal.")
        db.execute("DELETE FROM gym_sets WHERE owner=? AND batch=?", (g.uid, token))
        session.pop("gym_undo", None)
        return
    elif page == "journal" and action == "edit":
        row = db.execute("SELECT kind FROM gym_sets WHERE owner=? AND id=?", key).fetchone()
        if not row:
            abort(404)
        result = db.execute("UPDATE gym_sets SET amount=?,weight=? WHERE owner=? AND id=?",
                            (*measurements(row["kind"]), *key))
    elif page == "journal" and action == "remove":
        result = db.execute("DELETE FROM gym_sets WHERE owner=? AND id=?", key)
    else:
        abort(400)
    if result.rowcount != 1:
        abort(404)


def totals(rows):
    result = defaultdict(int)
    for row in rows:
        if row["kind"] in ("weight", "reps"):
            result["sets"] += 1
            result["reps"] += row["amount"]
            result["volume"] += (row["weight"] or 0) * row["amount"]
        else:
            result[row["kind"]] += row["amount"]
    return result


# Seek to each distinct exercise in the owner index, including deleted exercises.
# Fetch one prior best per exercise instead of sorting every historical set.
PRIOR_BEST = """
WITH RECURSIVE exercises(exercise) AS (
    SELECT MIN(exercise) FROM gym_sets WHERE owner=?
    UNION ALL
    SELECT (SELECT MIN(s.exercise) FROM gym_sets s
            WHERE s.owner=? AND s.exercise>e.exercise)
    FROM exercises e WHERE e.exercise IS NOT NULL
)
SELECT exercise,kind,name,weight,amount,occurred FROM gym_sets WHERE owner=? AND id IN (
    SELECT (SELECT s.id FROM gym_sets s WHERE s.owner=? AND s.exercise=e.exercise AND s.occurred<?
            ORDER BY COALESCE(s.weight,0) DESC,s.amount DESC,s.occurred,s.id LIMIT 1)
    FROM exercises e WHERE e.exercise IS NOT NULL
) ORDER BY occurred,id
"""


def records(db, week, rows):
    previous = db.execute(PRIOR_BEST, (g.uid,)*4 + (midnight(week),)).fetchall()
    best = {row["exercise"]: row for row in previous}
    prior = best.copy()
    improved = {}
    for row in rows:
        key = row["exercise"]
        old = best.get(key)
        if old is None or (row["weight"] or 0,row["amount"]) > (old["weight"] or 0,old["amount"]):
            best[key] = row
            if key in prior:
                improved[key] = prior[key]
    return sorted(best.values(), key=lambda r: (r["exercise"] in improved,r["occurred"]), reverse=True), improved


@bp.route("/", methods=["GET","POST"])
@bp.route("/exercises", endpoint="exercises", methods=["GET","POST"])
@bp.route("/journal", endpoint="journal", methods=["GET","POST"])
@bp.get("/progress", endpoint="progress")
def home():
    page = request.endpoint.split(".")[-1]
    now = datetime.now(g.zone)
    today = now.date()
    week = selected_week(today) if page in ("journal", "progress") else today
    days = [week + timedelta(days=i) for i in range(7)]
    grouped = defaultdict(list)
    exercises, rows, best, prior = [], [], [], []
    notice = None
    improved = {}
    with closing(connect()) as db, db:
        if request.method == "POST":
            lock(db)
            write(db, page, now)
            return redirect(url_for(".journal", week=week.isoformat()) if page=="journal" else request.path, 303)
        if page == "exercises":
            exercises = db.execute("SELECT * FROM gym_exercises WHERE owner=? ORDER BY archived,id",
                                   (g.uid,)).fetchall()
        if page == "home":
            exercises = db.execute("""SELECT e.*,s.id AS last_id,s.amount,s.weight FROM gym_exercises e
                LEFT JOIN gym_sets s ON s.id=(SELECT id FROM gym_sets WHERE owner=e.owner AND exercise=e.id
                ORDER BY occurred DESC,id DESC LIMIT 1)
                WHERE e.owner=? AND e.archived=0 ORDER BY e.id""", (g.uid,)).fetchall()
        if page == "progress":
            prior = db.execute("""SELECT kind,amount,weight,occurred FROM gym_sets
                                  WHERE owner=? AND occurred>=? AND occurred<?""",
                               (g.uid, midnight(week-timedelta(days=7)), midnight(week))).fetchall()
        if page in ("journal", "progress"):
            end = days[-1]
            rows = db.execute("""SELECT * FROM gym_sets WHERE owner=? AND occurred>=? AND occurred<?
                                ORDER BY occurred,id""", (g.uid, midnight(week), midnight(end+timedelta(days=1)))).fetchall()
            for row in rows:
                grouped[moment(row["occurred"]).date()].append(row)
        if page == "progress":
            best, improved = records(db, week, rows)
        if page == "home":
            token = session.pop("gym_notice", None)
            if token:
                notice = db.execute("SELECT name,batch FROM gym_sets WHERE owner=? AND batch=? LIMIT 1",
                                    (g.uid, token)).fetchone()
            if notice:
                session["gym_undo"] = token
    active_days = len(grouped)
    through = min(week + timedelta(days=6),today)
    comparable = [row for row in prior if moment(row["occurred"]).date() <= through-timedelta(days=7)]
    return render_template("gym/index.html", page=page, exercises=exercises, kinds=KINDS, now=now,
        improved=improved, active_days=active_days, through=through, comparable=comparable,
        notice=notice, days=days, week=week, previous=week-timedelta(days=7), following=week+timedelta(days=7),
        rows=rows, grouped=grouped, totals=totals, best=best, prior=prior, moment=moment)
