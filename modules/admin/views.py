from datetime import timedelta
from flask import render_template, request, abort, g
from sqlalchemy import func, or_
from models import db, User, ConsentReceipt
from auth import utcnow
from .models import Activity as A, Failure as F

def register(app):
    @app.route("/admin/consent", methods=["GET", "POST"])
    def admin_consent():
        if not g.get("admin"):
            abort(403)
        now = utcnow()
        email = request.form.get("email", "").strip().lower()[:254]
        page = max(1, min(request.form.get("page", 1, type=int), 5000))
        records = ConsentReceipt.query.filter(or_(ConsentReceipt.expires.is_(None),
                                                   ConsentReceipt.expires > now))
        if email:
            records = records.filter_by(email=email)
        rows = records.order_by(ConsentReceipt.accepted_at.desc(), ConsentReceipt.id.desc()
                                ).offset((page - 1) * 20).limit(21).all()
        return render_template("admin/consent.html", rows=rows[:20], more=len(rows)>20,
                               page=page, email=email, now=now)


    @app.get("/admin")
    @app.get("/admin/live", endpoint="admin_refresh")
    def admin_dashboard():
        if not g.get("admin"):
            abort(403)
        now=utcnow()
        query=request.args.get("q","").strip()[:254]
        kind=request.args.get("kind","")
        page=max(1,min(request.args.get("page",1,type=int),5000))
        cutoff=now-timedelta(hours=24)
        live=now-timedelta(seconds=60)
        today=A.query.filter(A.at>=cutoff,A.page.notin_(("admin_dashboard","admin_refresh")))
        counts=dict(today.with_entities(A.kind,func.count()).group_by(A.kind).all())
        users=today.with_entities(func.count(func.distinct(A.user_id))).scalar()
        seconds=today.with_entities(func.sum(A.seconds)).scalar() or 0
        actions=today.filter(A.kind=="click").with_entities(A.page,A.action,func.count().label("hits")).group_by(
            A.page,A.action).order_by(func.count().desc()).limit(8).all()
        active=today.filter(A.at>=live,A.user_id.isnot(None)).with_entities(
            A.user_id,func.max(A.id).label("latest")).group_by(A.user_id).subquery()
        online=db.session.query(User.email,A.page,A.action,A.at).select_from(active).join(
            A,active.c.latest==A.id).join(User,User.id==A.user_id).order_by(A.at.desc()).limit(30).all()
        totals=today.with_entities(A.user_id,func.sum(A.seconds).label("duration"),
            func.sum(db.case((A.kind=="click",1),else_=0)).label("clicks"),
            func.max(A.at).label("last_seen")).group_by(A.user_id).subquery()
        people=db.session.query(User.email,totals.c.duration,totals.c.clicks,totals.c.last_seen).outerjoin(
            totals,User.id==totals.c.user_id).filter(User.verified.is_(True))
        events=db.session.query(A,User.email,F).outerjoin(User,User.id==A.user_id).outerjoin(
            F,F.event_id==A.id).filter(A.at>=now-timedelta(days=30))
        if query:
            events=events.filter(or_(User.email.ilike("%"+query+"%"),A.reference==query,A.page==query,A.action==query))
            people=people.filter(User.email.ilike("%"+query+"%"))
        if kind in ("error","click","page","action","time"):
            events=events.filter(A.kind==kind)
        elif not query:
            events=events.filter(A.kind!="time",A.page!="admin_dashboard")
        items=events.order_by(A.id.desc()).offset((page-1)*40).limit(41).all()
        template="admin/live.html" if request.endpoint=="admin_refresh" else "admin/index.html"
        return render_template(template,now=now,counts=counts,seconds=seconds,users=users,online=online,
            people=people.order_by(totals.c.last_seen.desc().nullslast(),User.id).limit(40).all(),
            actions=actions,items=items[:40],more=len(items)>40,q=query,kind=kind,page=page,live=live)
