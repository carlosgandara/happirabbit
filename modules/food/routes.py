"""Reusable foods and historical per-serving values in hundredths, except fluids in milliliters."""
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
import re

from flask import Blueprint, abort, g, redirect, render_template, request, session, url_for
from modules.storage import connect, lock
from modules.entry_time import local_date, midnight, moment, selected_week

bp = Blueprint("food", __name__, url_prefix="/food")
FIELDS = {"calories": "Calories", "protein": "Protein (g)", "carbs": "Carbs (g)",
          "fat": "Fat (g)", "price": "Price ($)", "fluid_ml": "Fluids (L)"}
ICONS = "🍽️ ☕ 🍔 🍳 🥤 🍕 🥑 🍎 🌮 🥗 🍗 🍚 🥪 🥕 🥣 🥛 🍌 🥩 🥐 🍜 🍣 🍪 💧".split()


@bp.app_template_filter("food_value")
def display(n, key="", raw=False):
    if n is None:
        return "—"
    if key == "fluid_ml":
        liters = f"{Decimal(n) / 1000:.3f}".rstrip("0").rstrip(".")
        return liters if raw else liters + " L"
    value = Decimal(n) / 100
    if raw:
        return f"{value:.2f}".rstrip("0").rstrip(".")
    if key == "price":
        return f"${value:,.2f}"
    suffix = " cal" if key == "calories" else " g" if key else ""
    return f"{value:.2f}".rstrip("0").rstrip(".") + suffix


def amounts():
    result = []
    for key in FIELDS:
        value = request.form.get(key, "").strip()
        if not value:
            result.append(None)
        elif key == "fluid_ml":
            if not re.fullmatch(r"(?:[0-9]{1,6}(?:[.][0-9]{1,3})?|[.][0-9]{1,3})", value):
                abort(400, "Enter liters with up to three decimal places.")
            result.append(int(Decimal(value) * 1000))
        elif re.fullmatch(r"(?:[0-9]{1,7}(?:[.][0-9]{1,2})?|[.][0-9]{1,2})", value):
            result.append(int(Decimal(value) * 100))
        else:
            abort(400, "Use positive numbers or zero with up to two decimal places.")
    return result


def write(db, now, catalog, dashboard):
    action = request.form.get("action")
    item = request.form.get("id", type=int)
    uid = g.uid
    if catalog and action in ("create", "edit"):
        name = request.form.get("name", "").strip()
        icon = request.form.get("icon") or ICONS[0]
        if not 1 <= len(name) <= 60 or icon not in ICONS:
            abort(400)
        data = [name, icon, *amounts(), uid]
        if action == "create":
            db.execute("""INSERT INTO foods(name,icon,calories,protein,carbs,fat,price,fluid_ml,owner)
                          VALUES(?,?,?,?,?,?,?,?,?)""", data)
            return
        result = db.execute("""UPDATE foods SET name=?,icon=?,calories=?,protein=?,carbs=?,fat=?,price=?,fluid_ml=?
                               WHERE owner=? AND id=?""", data + [item])
    elif catalog and action in ("archive", "restore"):
        result = db.execute("UPDATE foods SET archived=? WHERE owner=? AND id=?",
                            (int(action == "archive"), uid, item))
    elif catalog and action == "delete":
        if request.form.get("confirm") != "yes":
            abort(400)
        result = db.execute("DELETE FROM foods WHERE owner=? AND id=?", (uid, item))
    elif dashboard and action == "log":
        token = request.form.get("entry_id", "")
        if not re.fullmatch("[0-9a-f]{32}", token):
            abort(400)
        food = db.execute("SELECT * FROM foods WHERE id=? AND owner=? AND archived=0",
                          (item, uid)).fetchone()
        if not food:
            abort(404)
        saved = db.execute("""INSERT INTO food_entries
            (owner,food_id,name,icon,occurred,quantity,calories,protein,carbs,fat,price,fluid_ml,receipt)
            VALUES (?,?,?,?,?,1,?,?,?,?,?,?,?) ON CONFLICT(receipt) DO NOTHING RETURNING id""",
            (uid, item, food["name"], food["icon"], int(now.timestamp()*1000),
             *(food[k] for k in FIELDS), f"{uid}:{token}")).fetchone()
        if saved:
            session["food_notice"] = saved[0]
        return
    elif dashboard and action == "undo":
        if not item or session.pop("food_undo", None) != item:
            abort(400, "Undo expired. Edit the entry in Journal.")
        result = db.execute("DELETE FROM food_entries WHERE owner=? AND id=?", (uid, item))
    elif not catalog and not dashboard and action == "delete":
        result = db.execute("DELETE FROM food_entries WHERE owner=? AND id=?", (uid, item))
    elif not catalog and not dashboard and action == "edit":
        quantity = request.form.get("quantity", type=int)
        if not quantity or not 1 <= quantity <= 999:
            abort(400)
        stamp = local_date(now)
        result = db.execute("""UPDATE food_entries SET quantity=?,occurred=?,calories=?,protein=?,
                               carbs=?,fat=?,price=?,fluid_ml=? WHERE owner=? AND id=?""",
                            [quantity, stamp, *amounts(), uid, item])
        if result.rowcount:
            return moment(stamp).date()
    else:
        abort(400)
    if result.rowcount != 1:
        abort(404)


def totals(rows):
    result = {}
    for row in rows:
        for key in FIELDS:
            if row[key] is not None:
                result[key] = result.get(key, 0) + row[key] * row["quantity"]
    return result


def patterns(days, daily, month):
    counts, costs = Counter(), Counter()
    for row in month:
        counts[row["name"]] += row["quantity"]
        if row["price"] is not None:
            costs[row["name"]] += row["quantity"] * row["price"]
    averages = {}
    for key in FIELDS:
        values = [daily[d][key] for d in days if key in daily[d]]
        if values:
            averages[key] = int((Decimal(sum(values))/len(values)).quantize(1, rounding=ROUND_HALF_UP))
    return dict(averages=averages, month_total=totals(month), popular=counts.most_common(5),
                spending=costs.most_common(5))


@bp.route("/", methods=["GET", "POST"])
@bp.route("/foods", methods=["GET", "POST"], endpoint="foods")
@bp.route("/journal", methods=["GET", "POST"], endpoint="journal")
@bp.get("/patterns", endpoint="patterns")
def home():
    page = request.endpoint.split(".")[-1]
    dashboard, catalog = page == "home", page == "foods"
    number = max(1, min(request.args.get("page", 1, type=int), 100000))
    now = datetime.now(g.zone)
    today = now.date()
    week = selected_week(today)
    days = [week + timedelta(days=i) for i in range(7)]
    month = today.replace(day=1)
    with closing(connect()) as db, db:
        if request.method == "POST":
            lock(db)
            changed = write(db, now, catalog, dashboard)
            if changed:
                return redirect(url_for(".journal", week=changed.isoformat()), 303)
            if page == "journal":
                return redirect(url_for(request.endpoint, week=week.isoformat()), 303)
            return redirect(url_for(request.endpoint, page=number) if number>1 else request.path, 303)
        foods = []
        if dashboard or catalog:
            sql = ("SELECT id,name,icon,calories,price,fluid_ml FROM foods WHERE owner=? AND archived=0 ORDER BY id"
                   if dashboard else "SELECT * FROM foods WHERE owner=? ORDER BY archived,id")
            foods = db.execute(sql+" LIMIT 41 OFFSET ?", (g.uid, (number-1)*40)).fetchall()
            if number>1 and not foods:
                return redirect(request.path, 303)
        def entries(start, stop):
            return db.execute("""SELECT * FROM food_entries WHERE owner=? AND occurred>=? AND occurred<?
                                 ORDER BY occurred DESC,id DESC""",
                              (g.uid, midnight(start), midnight(stop+timedelta(days=1)))).fetchall()
        saved = None
        if dashboard:
            token = session.pop("food_notice", None)
            if token:
                saved = db.execute("SELECT id,name FROM food_entries WHERE owner=? AND id=?", (g.uid, token)).fetchone()
                if saved:
                    session["food_undo"] = token
        rows = [] if catalog or dashboard else entries(week, days[-1])
        grouped = defaultdict(list)
        for row in rows:
            grouped[moment(row["occurred"]).date()].append(row)
        daily = {d: totals(grouped[d]) for d in days}
        extra = patterns(days, daily, entries(month, today)) if page == "patterns" else {}
    return render_template("food/"+page+".html", foods=foods[:40], number=number, more=len(foods)>40, rows=rows, fields_map=FIELDS,
        icons=ICONS, today=today, now=now, week=week, days=days,
        previous=week-timedelta(days=7), following=week+timedelta(days=7),
        grouped=grouped, daily=daily, total=totals(rows),
        saved=saved, **extra)
