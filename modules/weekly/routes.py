from contextlib import closing
import json
import secrets
import time
from hashlib import sha256
from datetime import datetime
from flask import g as context
from modules.storage import connect, lock
from .manage import manage, COLORS, save_plan
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from flask import send_from_directory, Flask, abort, redirect, render_template, request, session, url_for
from flask import Blueprint
from .backup import backups
from .reports import reports

bp=Blueprint("weekly",__name__,url_prefix="/weekly")
bp.register_blueprint(backups)
bp.register_blueprint(reports)

units = {
    "count": "Count",
    "hours": "Minutes",
    "dollars": "Dollars",
    "pages": "Pages",
    "visits": "Visits",
    "times": "Times",
    "once": "Checkbox",
}


@bp.app_template_filter()
def quick_amounts(goal):
    if goal["unit"] == "hours":
        return (15, 30, 60)
    if goal["unit"] == "dollars":
        return (25, 50, 100)
    if goal["target"] >= 100000:
        return (50, 100, 200)
    if goal["target"] >= 5000:
        return (5, 10, 20)
    return (1, 2, 3)



def monday(day):
    return day - timedelta(days=day.weekday())


def parse_day(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        abort(400)


@bp.app_template_filter()
def log_step(unit):
    return "0.01" if unit == "dollars" else "1"


@bp.app_template_filter()
def as_minutes(hundredths):
    return (int(hundredths) * 3 + 2) // 5


def as_hundredths(minutes):
    return (int(minutes) * 5 + 1) // 3


# Recover whole minutes per entry before summing, so three 20-minute logs equal an hour.
MINUTE_SUM = "SUM((amount * 3::bigint + 2) / 5)"


def amount(field, unit):
    if unit == "once":
        return 100
    # Keep the storage unit for historical goals and backups.
    minutes = unit == "hours"
    if minutes and field == "target" and request.form.get("target_unit") != "minutes":
        abort(400, "Reload the goal form and enter the target in minutes.")
    raw = request.form.get("minutes" if minutes and field == "amount" else field, "")
    try:
        n = Decimal(raw)
        if not n.is_finite() or not 0 < n <= 1000000000 or n.as_tuple().exponent < -2:
            abort(400)
        fractional = field == "amount" and unit == "dollars"
        if not fractional and n != n.to_integral_value():
            abort(400)
        return as_hundredths(n) if minutes else int(n * 100)
    except InvalidOperation:
        abort(400)


@bp.app_template_filter()
def fmt(n, unit):
    if unit == "hours":
        return duration(n)
    value = f"{n / 100:,.2f}".rstrip("0").rstrip(".")
    if unit == "count":
        return value
    if unit == "dollars":
        return "$" + value
    if unit == "once":
        return "Done" if n else "Open"
    if n == 100 and unit in ("visits", "times", "pages"):
        return "1 " + unit[:-1]
    return value + " " + unit


@bp.app_template_filter()
def duration(n):
    minutes = as_minutes(n)
    hours, minutes = divmod(minutes, 60)
    parts = [f"{int(hours)} hr"] if hours else []
    if minutes or not parts:
        parts.append(f"{minutes} min")
    return " ".join(parts)


def weekly_progress(db, week, today):
    owner = context.uid
    days = [week + timedelta(days=i) for i in range(7)]
    daily = {(r["goal"], r["day"]): as_hundredths(r["total"]) if r["unit"] == "hours" else r["total"]
             for r in db.execute(f"""
        SELECT goal, day, unit, CASE WHEN unit='hours' THEN {MINUTE_SUM} ELSE sum(amount) END AS total FROM weekly_logs JOIN goals ON goals.id=weekly_logs.goal
        WHERE owner=? AND day BETWEEN ? AND ? GROUP BY goal, day, unit
    """, (owner, str(week), str(days[-1])))}
    goals = []
    for row in db.execute("""
        SELECT g.*, s.weekdays, p.actions AS plan FROM goals g LEFT JOIN schedules s ON s.goal=g.id
        LEFT JOIN goal_plans p ON p.goal=g.id
        WHERE g.owner=? AND (g.start=? OR (g.start<? AND g.repeats=1))
          AND (g.until_day IS NULL OR g.until_day>?) AND (g.archived IS NULL OR g.archived>?)
        ORDER BY g.position,g.id
    """, (owner, str(week), str(week), str(week), str(week))):
        g = dict(row)
        g["plan"] = json.loads(g["plan"] or "[]")
        scheduled = [days[int(i)] for i in g["weekdays"] or ""]
        timed = g["unit"] == "hours"
        target = as_hundredths(as_minutes(g["target"])) if timed else g["target"]
        values = {d: daily.get((g["id"], str(d)), 0) for d in scheduled or days}
        # Extra work stays in the journal but cannot fill another day's target.
        amounts = (min(v, target) if scheduled else v for v in values.values())
        total = as_hundredths(sum(map(as_minutes, amounts))) if timed else sum(amounts)
        weekly_target = target * (len(scheduled) or 1)
        if timed and scheduled:
            weekly_target = as_hundredths(as_minutes(target) * len(scheduled))
        available = [d for d in scheduled if g["unit"] != "once" or values[d] < target]
        default_day = max((d for d in available if d <= today), default=min(available, default=None))
        g.update(default_day=default_day, schedule=scheduled, available=available, per_day=g["target"],
                 target=weekly_target, total=total,
                 completed_days=sum(v >= target for v in values.values()),
                 actual=sum(values.values()))
        goals.append(g)
    return goals, daily, days


def claim_entry(db, goal_id):
    """Claim a form once under the account lock, in the same transaction as its log."""
    entry = request.form.get("entry_id", "")
    if len(entry) != 32 or any(ch not in "0123456789abcdef" for ch in entry):
        abort(400, "Reload your dashboard and try again.")
    digest = sha256(f"{context.uid}:{goal_id}:{entry}".encode()).hexdigest()
    now = int(time.time())
    # Reserve a namespace for short-lived receipts in the existing attempts table.
    if secrets.randbelow(16) == 0:
        db.execute("""DELETE FROM attempts WHERE bucket IN
                      (SELECT bucket FROM attempts WHERE bucket LIKE ? AND expires < ? LIMIT 64)""",
                   ("entry:%", now))
    key = "entry:" + digest
    return db.execute("""INSERT INTO attempts(bucket,hits,expires) VALUES(?,1,?)
                        ON CONFLICT(bucket) DO NOTHING RETURNING bucket""",
                      (key, now + 86400)).fetchone() is not None


def local_today():
    return datetime.now(context.zone).date()


@bp.route("/", methods=["GET", "POST"])
@bp.route("/week", methods=["GET", "POST"], endpoint="week")
@bp.route("/journal", methods=["GET", "POST"], endpoint="journal")
@bp.get("/accomplishments", endpoint="accomplishments")
def home():
    accomplishments = request.endpoint == "weekly.accomplishments"
    dashboard = request.endpoint == "weekly.home"
    if dashboard and request.method == "GET" and "week" in request.args:
        return redirect(url_for(".week", week=request.args["week"]))
    journal = request.endpoint == "weekly.journal"
    today = local_today()
    current = monday(today)
    week = monday(parse_day(request.args.get("week", today.isoformat())))
    if week > current or week.year < 1900:
        abort(400)
    end = week + timedelta(days=6)
    with closing(connect()) as db, db:
        if request.method == "POST":
            lock(db)
            action = request.form.get("action")
            if action == "create":
                name = request.form.get("name", "").strip()
                unit = request.form.get("unit")
                if unit not in units:
                    abort(400)
                if week != current or not 1 <= len(name) <= 60:
                    abort(400)
                selected = request.form.getlist("weekday")
                if any(d not in tuple("0123456") for d in selected):
                    abort(400)
                schedule = "".join(sorted(set(selected)))
                target = amount("target", unit)
                goal_id = db.execute("INSERT INTO goals(owner,name,unit,target,start,repeats) VALUES(?,?,?,?,?,?) RETURNING id",
                                     (context.uid, name, unit, target, str(week), int("repeat" in request.form))).fetchone()[0]
                save_plan(db, goal_id)
                if schedule:
                    db.execute("INSERT INTO schedules VALUES(?,?)", (goal_id, schedule))
            elif action == "delete":
                if request.endpoint != "weekly.week" or week != current or request.form.get("confirm") != "yes":
                    abort(400)
                result = db.execute("DELETE FROM goals WHERE owner=? AND id=? AND until_day IS NULL",
                                    (context.uid,request.form.get("id",type=int)))
                if not result.rowcount:
                    abort(404)
            elif action in ("edit", "archive", "restore", "up", "down"):
                if week != current:
                    abort(400)
                manage(db, action, week, amount)
            elif action == "edit-entry":
                row = db.execute("""SELECT g.unit FROM weekly_logs l JOIN goals g ON l.goal=g.id
                     WHERE l.id=? AND g.owner=? AND l.day BETWEEN ? AND ?""",
                     (request.form["id"],context.uid,str(week),str(end))).fetchone()
                if not row or row["unit"] == "once":
                    abort(404)
                db.execute("UPDATE weekly_logs SET amount=? WHERE id=?",
                           (amount("amount",row["unit"]),request.form["id"]))
            elif action == "undo":
                db.execute("DELETE FROM weekly_logs WHERE id=? AND day BETWEEN ? AND ? AND goal IN (SELECT id FROM goals WHERE owner=?)",
                           (request.form["id"], str(week), str(end), context.uid))
            elif action == "log":
                day = parse_day(request.form.get("day"))
                goal = db.execute("""SELECT g.*, s.weekdays, p.actions AS plan FROM goals g LEFT JOIN schedules s ON s.goal=g.id
                    LEFT JOIN goal_plans p ON p.goal=g.id WHERE g.id=? AND g.owner=? AND (until_day IS NULL OR until_day>?) AND (archived IS NULL OR archived>?)""", (request.form["id"],context.uid,str(week),str(week))).fetchone()
                if not goal or not week <= day <= end or goal["start"] > str(week):
                    abort(400)
                if not goal["repeats"] and goal["start"] != str(week):
                    abort(400)
                if day > today and not goal["weekdays"]:
                    abort(400)
                start_day, end_day = week, end
                if goal["weekdays"]:
                    if str(day.weekday()) not in goal["weekdays"]:
                        abort(400)
                    start_day = end_day = day
                entry = amount("amount", goal["unit"])
                if not claim_entry(db, goal["id"]):
                    return redirect("/weekly/" if dashboard else url_for(request.endpoint, week=str(week)), 303)
                timed = goal["unit"] == "hours"
                aggregate = MINUTE_SUM if timed else "sum(amount)"
                previous_total = db.execute(
                    f"SELECT COALESCE({aggregate},0) FROM weekly_logs WHERE goal=? AND day BETWEEN ? AND ?",
                    (goal["id"], str(start_day), str(end_day))).fetchone()[0]
                if goal["unit"] == "once" and previous_total:
                    abort(409)
                saved_id = db.execute("INSERT INTO weekly_logs(goal,day,amount,performed_day) VALUES(?,?,?,?) RETURNING id",
                           (goal["id"], str(day), entry, str(min(today, day)))).fetchone()[0]
                helped = request.form.getlist("helped")
                if helped:
                    plan = json.loads(goal["plan"] or "[]")
                    if not plan or len(set(helped)) != len(helped) or not set(helped) <= set(plan):
                        abort(400, "The plan changed. Reopen the goal and try again.")
                    db.execute("INSERT INTO weekly_log_plans(entry,actions) VALUES(?,?)",
                               (saved_id, json.dumps(helped)))
                session["weekly_notice"] = {
                    "id": saved_id, "amount": entry, "unit": goal["unit"],
                    "name": goal["name"] + (day.strftime(" · %a") if goal["weekdays"] else ""),
                    "completed": previous_total < (as_minutes(goal["target"]) if timed else goal["target"])
                                 <= previous_total + (as_minutes(entry) if timed else entry),
                }
            else:
                abort(400)
            if dashboard:
                return redirect("/weekly/", 303)
            return redirect(url_for(request.endpoint, week=str(week)), 303)
        goals, daily, days = weekly_progress(db, week, today)
        archived = []
        if request.endpoint == "weekly.week" and week == current:
            archived = db.execute("SELECT id,name FROM goals WHERE owner=? AND archived IS NOT NULL AND until_day IS NULL ORDER BY id DESC", (context.uid,)).fetchall()
        logs, history = [], {}
        if accomplishments:
            for offset in range(1, 5):
                start = week - timedelta(weeks=offset)
                past, _, _ = weekly_progress(db, start, today)
                wins = [g for g in past if g["total"] >= g["target"]]
                if wins:
                    history[start] = wins
        if journal:
            logs = db.execute("""SELECT l.*,g.name,g.unit FROM weekly_logs l JOIN goals g ON g.id=l.goal
                                WHERE g.owner=? AND day BETWEEN ? AND ? ORDER BY COALESCE(l.performed_day,l.day) DESC,l.id DESC LIMIT 100""",
                              (context.uid, str(week), str(end))).fetchall()
    return render_template("weekly/index.html", goals=goals, dashboard=dashboard, journal=journal, daily=daily, history=history, accomplishments=accomplishments,
                           days=days, archived=archived, colors=COLORS,
                           today=today, logs=logs, units=units,
                           week=week, end=end, last=min(today,end), current=current,
                           previous=week-timedelta(days=7), following=week+timedelta(days=7),
                           done=sum(g["total"] >= g["target"] for g in goals))
