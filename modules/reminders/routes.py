from contextlib import closing
import secrets
from datetime import timedelta
from flask import g, current_app
from .delivery import wake
from modules.storage import connect, lock
from .manage import moment, save, act, clock, label
from flask import Flask, abort, redirect, render_template, request, session, url_for
from flask import Blueprint
from auth import csrf_token
from .backup import backups
from .reports import reports

bp=Blueprint("reminders",__name__,url_prefix="/reminders")
bp.register_blueprint(backups)
bp.register_blueprint(reports)
bp.add_app_template_filter(label,"repeat_label")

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

@bp.get("/history")
def history():
    return show("history")

def show(view):
    page=max(1,min(100000,request.args.get("page",1,type=int)))
    now=clock()
    selected=None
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
            sql="""SELECT r.name,e.* FROM reminder_events e JOIN reminders r ON r.id=e.reminder
                   WHERE r.owner=? ORDER BY e.occurred DESC,e.id DESC"""
        else:
            sql="SELECT * FROM reminders WHERE owner=?"
            if view=="dashboard":
                sql+=" AND state='active'"
            sql+=" ORDER BY CASE WHEN state IN ('archived','archived_finished') THEN 1 ELSE 0 END,state,due,id"
            if view=="reminders" and "edit" in request.args:
                selected=db.execute("SELECT * FROM reminders WHERE owner=? AND id=?",
                                    (g.uid,request.args.get("edit",type=int))).fetchone()
                if not selected or selected["state"].startswith("archived"):
                    abort(404)
        rows=db.execute(sql+" LIMIT 31 OFFSET ?",(g.uid,(page-1)*30)).fetchall()
    return render_template("reminders/"+view+".html",rows=rows[:30],more=len(rows)>30,page=page,
                           edit=selected,now=now,mode=view.title())
