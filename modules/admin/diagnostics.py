"""Operational events with a fixed vocabulary. Never store raw request data."""
import json
import os
import secrets
import time
import traceback
from datetime import timedelta
from pathlib import Path
from flask import abort, current_app, g, jsonify, redirect, render_template, request, session
from itsdangerous import URLSafeTimedSerializer, BadData
from sqlalchemy import func
from werkzeug.exceptions import HTTPException
from auth import utcnow
from models import db, User
from .models import AdminGrant, Activity, Failure

ADMIN=os.getenv("ADMIN_EMAIL", "").strip().lower()
RELEASE=(os.getenv("RAILWAY_GIT_COMMIT_SHA") or os.getenv("APP_REVISION") or "local")[:64]
CONTROLS=("Time Tracker","Weekly Rabbit","RabbitDot","Rabbit Reminder","Home","Account","Password settings",
          "Sign Out","Sign out","Timer","Weekly Journal","Activities","Dashboard","Goals","Journal","Accomplishments",
          "Dots","Patterns","Reminders","History","Done","Skip","Pause","Resume","Snooze 10 min","Save reminder",
          "Add reminder","Add goal","Add dot","Save","Cancel","Edit","Delete","Undo","Log","Start","Stop",
          "Change Password","Export Database","Import Database","Delete Account","User","Administrator",
          "Open app menu","Close menu","Previous week","Next week","Sign in","Register","Continue with Google",
          "Create an account","Forgot password?","Activity tile","Record dot","Log goal","Link","Button","Field","Select","Checkbox",
          "View report","Next","Previous","Open dialog","Download","Confirm","Close","More","Option","Control")

def allowed():
    uid=g.get("user_id")
    if not uid or not ADMIN:
        return False
    return db.session.execute(db.select(User.id).join(AdminGrant, AdminGrant.user_id==User.id)
        .where(User.id==uid, User.verified.is_(True), User.email==ADMIN)).first() is not None

def save(kind,page,action,*,status=None,seconds=0,elapsed=0,problem=None,uid=None,reference=None):
    ref=reference or secrets.token_hex(12)
    row=dict(user_id=uid,at=utcnow(),kind=kind,page=page,action=action,status=status,
             elapsed_ms=elapsed,seconds=seconds,reference=ref)
    persist([(row, problem)], ref)
    return ref


def persist(events, ref):
    for row, problem in events:
        if problem:
            category,location=problem
            current_app.logger.warning(json.dumps(dict(reference=ref,category=category,location=location,
                                         route=row["page"],status=row.get("status"),release=RELEASE)))
    try:
        with db.engine.begin() as connection:
            routine = [row for row, problem in events if not problem]
            if routine:
                connection.execute(Activity.__table__.insert(), routine)
            for row, problem in events:
                if problem:
                    category, location = problem
                    result = connection.execute(Activity.__table__.insert().values(**row))
                    connection.execute(Failure.__table__.insert().values(event_id=result.inserted_primary_key[0],
                        category=category,location=location[:700],release=RELEASE))

    except Exception as exc:
        current_app.logger.error("Activity write failed %s %s",ref,type(exc).__name__)

def describe(exc):
    base=Path(current_app.root_path)
    frames=[]
    for item in traceback.extract_tb(exc.__traceback__):
        file=Path(item.filename)
        if file.is_relative_to(base) and ".venv" not in file.parts:
            frames.append(f"{file.relative_to(base).as_posix()}:{item.lineno} {item.name}")
    return type(exc).__name__," → ".join(frames[-6:]) or "Application boundary"

def background(exc,action,uid=None):
    return save("error","reminders.worker",action,uid=uid,problem=describe(exc),status=getattr(exc,"code",None))

def start(app):
    @app.before_request
    def identify():
        g.ref=secrets.token_hex(12)
        g.started=time.monotonic()

    @app.errorhandler(Exception)
    def report(exc):
        if isinstance(exc,HTTPException):
            return exc
        db.session.rollback()
        g.problem=describe(exc)
        if request.is_json or request.path.startswith("/api/"):
            return jsonify(error="Request failed",reference=g.ref),500
        return render_template("failure.html",reference=g.ref),500

    @app.after_request
    def audit(response):
        if not g.get("ref"):
            return response
        response.headers["X-Request-ID"]=g.ref
        endpoint=request.endpoint or "unknown"
        status=response.status_code
        if endpoint in ("static","auth.health","auth.operations") or (status<400 and endpoint in ("pulse","active_timer","admin_refresh")):
            return response
        if status < 400 and not app.config["USAGE_ANALYTICS"]:
            security = request.method == "POST" and (
                request.blueprint == "auth" or endpoint in {
                    "choose_mode", "change_password", "delete_profile", "import_profile", "import_profile_backup"
                })
            if not security and endpoint != "export_database":
                return response
        elapsed=int(1000*(time.monotonic()-g.started))
        problem=g.get("problem")
        if status>=400 and not problem:
            problem=(f"HTTP {status}",endpoint)
        kind="error" if problem else "page" if request.method=="GET" else "action"
        action=request.method
        if request.method=="POST" and not request.is_json and status<400:
            value=request.form.get("action")
            if value in ("create","log","edit","delete","archive","restore","done","snooze","skip","pause","resume","undo","add","update","import"):
                action=value
        uid=g.get("user_id")
        if endpoint in ("delete_profile","close_account") and status==303:
            uid=None
        db.session.remove()
        save(kind,endpoint,action,status=status,problem=problem,elapsed=elapsed,uid=uid,reference=g.ref)
        if status>=400 and not response.is_streamed and response.mimetype=="text/html" and status!=500:
            note=f'<p style="text-align:center;font:14px system-ui">Support ID · {g.ref}</p>'
            response.set_data(response.get_data()+note.encode())
        return response

def signer():
    return URLSafeTimedSerializer(current_app.secret_key,salt="interaction-page-v1")

def install(app):
    from .views import register
    register(app)

    @app.before_request
    def select_mode():
        if not g.get("user_id"):
            return
        g.can_admin=allowed()
        g.admin=g.can_admin and session.get("admin_login")==g.login_id
        if request.endpoint in ("admin_dashboard","admin_refresh") and not g.admin:
            abort(403)

    @app.route("/choose",methods=["GET","POST"])
    def choose_mode():
        if not g.get("can_admin"):
            abort(403)
        if request.method=="POST":
            mode=request.form.get("mode")
            if mode not in ("user","admin"):
                abort(400)
            session["mode_login"]=g.login_id
            session.pop("admin_login",None)
            if mode=="admin":
                session["admin_login"]=g.login_id
                return redirect("/admin",303)
            return redirect("/",303)
        return render_template("choose.html")

    @app.context_processor
    def page_metadata():
        if not g.get("login_id"):
            return {}
        return {"event_page":signer().dumps([g.login_id,request.endpoint,g.ref]),"controls":CONTROLS}

    @app.post("/interaction")
    def pulse():
        if not request.is_json or not request.content_length or request.content_length>2048:
            abort(400)
        data=request.get_json()
        if not isinstance(data,dict) or not isinstance(data.get("page"),str):
            abort(400)
        try:
            sid,page,ref=signer().loads(data["page"],max_age=86400)
        except BadData:
            abort(400)
        if sid!=g.login_id:
            abort(403)
        batch=data.get("events",[data])
        if not isinstance(batch,list) or not 1<=len(batch)<=10:
            abort(400)
        events=[]
        for item in batch:
            if not isinstance(item,dict):
                abort(400)
            kind,action,seconds,problem=validate_event(item)
            if not app.config["USAGE_ANALYTICS"]:
                if not problem:
                    continue
                seconds = 0
            events.append((dict(user_id=g.user_id,at=utcnow(),kind=kind,page=page,action=action,
                                elapsed_ms=0,seconds=seconds,reference=ref),problem))
        db.session.remove()
        if events:
            persist(events,ref)
        return "",204


def validate_event(data):
    action=data.get("action")
    seconds=data.get("seconds",0)
    if type(seconds)!=int or not 0<=seconds<=(60 if data.get("action")=="Active" else 20):
        abort(400)
    problem=None
    if action in CONTROLS:
        kind="click"
    elif action=="Active":
        kind="time"
    elif action in ("Browser error","Unhandled promise","Resource failed"):
        kind="error"
        line=data.get("line")
        file=data.get("file")
        if file not in ("app.js","weekly.js","dots.js","reminders.js","activity.js","schedule.js","neon-signup.bundle.js"):
            file="page"
        problem=(action,f"{file}:{line if type(line)==int and 0<line<1000000 else 0}")
    else:
        abort(400)
    return kind,action,seconds,problem
