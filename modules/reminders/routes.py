from contextlib import closing
import secrets
from datetime import timedelta
from flask import g, current_app
from .delivery import wake
from modules.storage import connect, lock
from .manage import moment, save, act, clock, label, midnight, weekdays, ICONS
from .calendar_view import calendar_page
from flask import Flask, abort, redirect, render_template, request, session, url_for
from flask import Blueprint
from auth import csrf_token
from .backup import backups
from .reports import reports

bp=Blueprint("reminders",__name__,url_prefix="/reminders")
bp.register_blueprint(backups)
bp.register_blueprint(reports)
bp.add_app_template_filter(label,"repeat_label")

@bp.context_processor
def reminder_icons():
    return {"reminder_icons": ICONS}


@bp.after_request
def reschedule(response):
    if request.method == "POST" and response.status_code < 400:
        wake(current_app)
    return response


@bp.route("/",methods=["GET","POST"])
def home():
    return show("dashboard")

@bp.route("/reminders",methods=["GET","POST"])
def reminders():
    return show("reminders")

bp.add_url_rule("/calendar", "calendar", calendar_page)

@bp.get("/history")
def history():
    return show("history")

def show(view):
    page=max(1,min(100000,request.args.get("page",1,type=int)))
    now=clock()
    selected=None
    overdue=[]
    older=max(1,min(100000,request.args.get("older",1,type=int)))
    today=moment(now).date()
    params=(g.uid,)
    with closing(connect()) as db, db:
        if request.method=="POST":
            lock(db)
            action=request.form.get("action")
            if action in ("create","edit"):
                save(db)
                return redirect("/reminders/",303)
            act(db,action)
            return redirect(request.path,303)
        if view=="history":
            sql="""SELECT r.name,e.*,i.icon FROM reminder_events e JOIN reminders r ON r.id=e.reminder LEFT JOIN reminder_icons i ON i.reminder=r.id
                   WHERE r.owner=? ORDER BY e.occurred DESC,e.id DESC"""
        elif view=="dashboard":
            params=(g.uid,midnight(today))
            active="SELECT r.*,i.icon FROM reminders r LEFT JOIN reminder_icons i ON i.reminder=r.id WHERE owner=? AND state='active' AND due"
            sql=active+">=? ORDER BY due,id"
            overdue=db.execute(active+"<? ORDER BY due DESC,id DESC LIMIT 31 OFFSET ?",
                               params+((older-1)*30,)).fetchall()
        else:
            sql="SELECT r.*,i.icon FROM reminders r LEFT JOIN reminder_icons i ON i.reminder=r.id WHERE owner=?"
            sql+=" ORDER BY CASE WHEN state IN ('archived','archived_finished') THEN 1 ELSE 0 END,state,due,id"
            if view=="reminders" and "edit" in request.args:
                selected=db.execute("SELECT r.*,i.icon FROM reminders r LEFT JOIN reminder_icons i ON i.reminder=r.id WHERE owner=? AND id=?",
                                    (g.uid,request.args.get("edit",type=int))).fetchone()
                if not selected or selected["state"].startswith("archived"):
                    abort(404)
        rows=db.execute(sql+" LIMIT 31 OFFSET ?",params+((page-1)*30,)).fetchall()
    return render_template("reminders/"+view+".html",rows=rows[:30],more=len(rows)>30,page=page,
                           edit=selected,now=now,mode=view.title(),today=today,older=older,
                           overdue=overdue,selected_days=weekdays(selected) if selected else [])
