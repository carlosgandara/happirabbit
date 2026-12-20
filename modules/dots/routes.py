from contextlib import closing
import json
from models import db as orm
from . import checklists
from datetime import datetime, timedelta, date
from flask import g as context
from modules.storage import connect, lock
from .manage import manage, COLORS
from modules.entry_time import moment, local_date, midnight, selected_week
from flask import Flask, abort, redirect, render_template, request, session, url_for
from flask import Blueprint
from auth import csrf_token
from .backup import backups
from .reports import reports

bp=Blueprint("dots",__name__,url_prefix="/dots")
bp.register_blueprint(backups)
bp.register_blueprint(reports)
bp.add_app_template_filter(moment,"moment")
bp.add_app_template_filter(checklists.elapsed,"dot_duration")

@bp.get("/dots")
@bp.post("/dots")
def dots():
    with closing(connect()) as db, db:
        if request.method == "POST":
            lock(db)
            manage(db)
            return redirect("/dots/dots", 303)
        rows = db.execute("SELECT d.*,c.items,r.cents FROM dots d LEFT JOIN dot_checklists c ON c.dot=d.id LEFT JOIN dot_rates r ON r.dot=d.id WHERE owner=? ORDER BY archived,id", (context.uid,)).fetchall()
    for row in rows:
        row["items"] = json.loads(row["items"] or "[]")
    return render_template("dots/dots.html", dots=rows, colors=COLORS, mode="Dots")


def save_event(db, now):
    action = request.form.get("action")
    if action == "add":
        dot = db.execute("SELECT id,name FROM dots WHERE id=? AND owner=? AND archived=0",
                         (request.form.get("id", type=int), context.uid)).fetchone()
        if not dot:
            abort(404)
        key = request.form.get("entry_id", "")
        if len(key) != 32 or any(c not in "0123456789abcdef" for c in key):
            abort(400)
        stamp = local_date(now)
        db.execute("""INSERT INTO events(dot,occurred,receipt) VALUES(?,?,?)
                            ON CONFLICT(receipt) DO NOTHING RETURNING id""",
                           (dot["id"],stamp,f"{context.uid}:{key}")).fetchone()
        return moment(stamp).date()
    event_id = request.form.get("id", type=int)
    owned = " WHERE id=? AND dot IN (SELECT id FROM dots WHERE owner=?)"
    if action in ("undo", "delete"):
        result = db.execute("DELETE FROM events"+owned,(event_id,context.uid))
    elif action == "edit":
        stamp = local_date(now)
        result = db.execute("UPDATE events SET occurred=?"+owned,(stamp,event_id,context.uid))
    else:
        abort(400)
    if not result.rowcount:
        abort(404)
    return moment(stamp).date() if action == "edit" else None


def dot_label(total, latest, today):
    if total:
        return f"Today: {total} time" + ("s" if total != 1 else "")
    if latest is None:
        return "Never logged"
    days = (today - moment(latest).date()).days
    if days == 1:
        return "Last: yesterday"
    if days % 7 == 0:
        weeks = days // 7
        return f"Last: {weeks} week" + ("s" if weeks != 1 else "") + " ago"
    return f"Last: {days} days ago"


@bp.route("/", methods=["GET","POST"])
@bp.route("/journal", methods=["GET","POST"], endpoint="journal")
@bp.get("/patterns", endpoint="patterns")
def home():
    now = datetime.now(context.zone)
    today = now.date()
    week = selected_week(today)
    dashboard = request.endpoint == "dots.home"
    journal = request.endpoint == "dots.journal"
    checklist = None
    if dashboard and request.method=="POST" and request.form.get("action")=="log":
        selected = checklists.tap(now)
        orm.session.commit()
        return redirect(url_for(".home", checklist=selected),303)
    with closing(connect()) as db, db:
        if request.method == "POST":
            lock(db)
            if dashboard and request.form.get("action") in ("draft","finish"):
                finish = request.form["action"] == "finish"
                checklists.update(db,now,finish)
                return redirect("/dots/",303) if finish else ("",204)
            day = save_event(db, now)
            if dashboard:
                return redirect("/dots/",303)
            return redirect(url_for(".journal",week=str(day or week)),303)
        if dashboard and "checklist" in request.args:
            checklist = checklists.current(db,request.args.get("checklist",type=int))
        first = today if dashboard else week
        stop = first + timedelta(days=1 if dashboard else 7)
        bounds = (context.uid,midnight(first),midnight(stop))
        dots = db.execute("""SELECT d.*,count(e.id) AS total,
            coalesce(max(e.occurred), CASE WHEN ? THEN
                (SELECT prior.occurred FROM events prior WHERE prior.dot=d.id AND prior.occurred<?
                 ORDER BY prior.occurred DESC LIMIT 1) END) AS latest
            FROM dots d LEFT JOIN events e ON d.id=e.dot AND e.occurred>=? AND e.occurred<?
            WHERE d.owner=? GROUP BY d.id ORDER BY d.archived,d.id""",
            (dashboard,bounds[1],bounds[1],bounds[2],context.uid)).fetchall()
        rows, daily, more = [], {}, False
        if journal:
            page = request.args.get("page", 1, type=int)
            if not 1 <= page <= 100000:
                abort(400)
            rows = db.execute("""SELECT e.id,e.occurred,d.name,d.color,x.completed,x.duration,r.cents,r.earned FROM events e
                LEFT JOIN dot_earnings r ON r.event=e.id
                LEFT JOIN dot_event_details x ON x.event=e.id
                JOIN dots d ON d.id=e.dot WHERE d.owner=? AND e.occurred>=? AND e.occurred<?
                ORDER BY e.occurred DESC,e.id DESC LIMIT 51 OFFSET ?""", (*bounds,(page-1)*50)).fetchall()
            more = len(rows)>50
            rows = rows[:50]
            for row in rows:
                row["completed"] = json.loads(row["completed"] or "[]")
        elif not dashboard:
            for i in range(7):
                day = week+timedelta(days=i)
                for row in db.execute("""SELECT e.dot,count(*) AS n FROM events e JOIN dots d ON d.id=e.dot
                        WHERE d.owner=? AND e.occurred>=? AND e.occurred<? GROUP BY e.dot""",
                        (context.uid,midnight(day),midnight(day+timedelta(days=1)))):
                    daily[row["dot"],day] = row["n"]
    return render_template("dots/dashboard.html" if dashboard else "dots/journal.html" if journal else "dots/patterns.html",
        mode="Dashboard" if dashboard else "Journal" if journal else "Patterns", dots=dots,checklist=checklist,now=now,dot_label=dot_label,
        week=week,days=[week+timedelta(days=i) for i in range(7)],previous=week-timedelta(days=7),
        following=week+timedelta(days=7),rows=rows,daily=daily,page=page if journal else 1,more=more)
