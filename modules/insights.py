"""Today's timer sessions and their explicitly linked dots, scoped to the signed-in user."""
from contextlib import closing
from datetime import datetime, UTC
import json

from flask import Blueprint, g, render_template, request
from modules.storage import connect

bp = Blueprint("insights", __name__, url_prefix="/insights")


def span(seconds):
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return " ".join(f"{n} {unit}" for n,unit in ((hours,"hr"),(minutes,"min"),(seconds,"sec")) if n) or "0 sec"


def clock(stamp, zone):
    return stamp.replace(tzinfo=UTC).astimezone(zone).strftime("%I:%M %p").lstrip("0")


def summarize(rows, start, end, zone):
    groups = {}
    sessions = {}
    total = 0
    for kind, key, name, begin, finish in rows:
        begin = max(begin,start)
        running = finish is None or finish > end
        finish = min(finish or end,end)
        if finish < begin:
            continue
        seconds = int((finish-begin).total_seconds())
        item = dict(start=clock(begin,zone), end=clock(finish,zone), running=running,
                    duration=span(seconds), dots=[])
        sessions[(kind,key)] = item
        group = groups.setdefault(name,dict(name=name,seconds=0,sessions=[]))
        group["seconds"] += seconds
        group["sessions"].append(item)
        total += seconds
    ranked = sorted(groups.values(),key=lambda group: -group["seconds"])
    for group in ranked:
        group["duration"] = span(group["seconds"])
        group["share"] = round(group["seconds"]*100/total,1) if total else 0
    return ranked, sessions, total


@bp.get("/")
def home():
    if not ("tz" in request.args or "offset" in request.args):
        return render_template("insights.html", locating=True)
    now = datetime.now(g.zone)
    start = now.replace(hour=0,minute=0,second=0,microsecond=0,fold=0).astimezone(UTC).replace(tzinfo=None)
    end = now.astimezone(UTC).replace(tzinfo=None)
    with closing(connect()) as db, db:
        rows = db.execute("""
            SELECT 'log',id,coalesce(activity,color),timestamp-duration*interval '1 second' AS began,timestamp
              FROM logs WHERE owner_id=? AND timestamp BETWEEN ? AND ?
            UNION ALL SELECT 'watch',id,coalesce(activity,color),start_time,NULL
              FROM timer_sessions WHERE owner_id=?
            UNION ALL SELECT 'countdown',id,activity,start_time,end_time
              FROM countdowns WHERE owner_id=? AND end_time>?
            ORDER BY began DESC""",(g.uid,start,end,g.uid,g.uid,start))
        groups,sessions,total = summarize(rows,start,end,g.zone)
        if sessions:
            ids = [[key for source,key in sessions if source==kind]
                   for kind in ("log","watch","countdown")]
            for log,watch,countdown,name,items in db.execute("""
                SELECT t.log_id,t.stopwatch,t.countdown,d.name,x.completed
                FROM timer_dots t JOIN events e ON e.id=t.event JOIN dots d ON d.id=e.dot
                LEFT JOIN dot_event_details x ON x.event=e.id
                WHERE d.owner=? AND (t.log_id=ANY(?) OR t.stopwatch=ANY(?) OR t.countdown=ANY(?))
                  AND e.occurred BETWEEN ? AND ? ORDER BY e.occurred/1000,e.id""",
                (g.uid,*ids,int(start.replace(tzinfo=UTC).timestamp()*1000),int(now.timestamp()*1000))):
                key = ("log",log) if log is not None else ("watch",watch) if watch is not None else ("countdown",countdown)
                sessions[key]["dots"].append((name,json.loads(items or "[]")))
    return render_template("insights.html",now=now,groups=groups,total=span(total),
                           leaders=[group["name"] for group in groups if total and group["seconds"]==groups[0]["seconds"]])
