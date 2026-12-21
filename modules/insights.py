"""Personal timer and dot summaries for Today and Activity History."""
from contextlib import closing
from calendar import month_name, day_name
from collections import Counter
import re
from datetime import date, datetime, timedelta, UTC
import json

from flask import Blueprint, abort, g, render_template, request
from modules.entry_time import midnight, moment
from modules.dots.manage import COLORS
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


def dollars(cents):
    return f"${cents//100:,}.{cents%100:02d}"


def year_totals(db, dot, boundaries):
    # Calendar boundaries in milliseconds keep DST and fixed offsets consistent with RabbitDot.
    return {index: (count, seconds, cents) for index,count,seconds,cents in db.execute("""
        SELECT bucket,count(*),sum(duration) FILTER (WHERE sequence=1),sum(earned)
        FROM (SELECT width_bucket(e.occurred,?::bigint[]) AS bucket,
              coalesce(x.duration,l.duration) AS duration,r.earned,
              row_number() OVER (PARTITION BY t.log_id, CASE WHEN t.log_id IS NULL THEN e.id END
                                 ORDER BY e.occurred,e.id) AS sequence
        FROM events e JOIN dots d ON d.id=e.dot
        LEFT JOIN dot_event_details x ON x.event=e.id
        LEFT JOIN dot_earnings r ON r.event=e.id
        LEFT JOIN timer_dots t ON t.event=e.id
        LEFT JOIN logs l ON l.id=t.log_id AND l.owner_id=d.owner
        WHERE d.owner=? AND e.dot=? AND e.occurred>=? AND e.occurred<?) AS daily GROUP BY bucket
        """,(boundaries,g.uid,dot,boundaries[0],boundaries[-1]))}


def day_entries(db,dot,day,page):
    rows = db.execute("""
        SELECT e.occurred,x.completed,coalesce(x.duration,l.duration),r.cents,r.earned
        FROM events e JOIN dots d ON d.id=e.dot
        LEFT JOIN dot_event_details x ON x.event=e.id
        LEFT JOIN dot_earnings r ON r.event=e.id
        LEFT JOIN timer_dots t ON t.event=e.id
        LEFT JOIN logs l ON l.id=t.log_id AND l.owner_id=d.owner
        WHERE d.owner=? AND e.dot=? AND e.occurred>=? AND e.occurred<?
        ORDER BY e.occurred,e.id LIMIT 26 OFFSET ?""",
        (g.uid,dot,midnight(day),midnight(day+timedelta(days=1)),25*(page-1)))
    return [dict(time=moment(stamp).strftime("%I:%M:%S %p %Z").lstrip("0"),
                 checks=json.loads(items or "[]"), duration=span(seconds) if seconds is not None else None,
                 rate=dollars(rate) if rate is not None else None,
                 earned=dollars(earned) if earned is not None else None)
            for stamp,items,seconds,rate,earned in rows]


def discoveries(days, totals, today):
    """Describe logged observations only. Compare complete local days within the selected period."""
    records = {days[n-1]: totals[n] for n in sorted(totals)}
    if not records:
        return []
    first, last = min(records), max(records)
    notes = []

    def average(dates):
        return (dates[-1]-dates[0]).days / (len(dates)-1)

    def gap_text(gap):
        return "1 day" if gap == 1 else f"{gap:.1f} days"

    def change(a,b,formatter):
        if a == b:
            return "unchanged"
        return formatter(abs(a-b)) + (" more" if a>b else " less")

    if today in days and len(records)>=3:
        gap = (today-last).days
        usual = average(list(records))
        if gap > usual:
            notes.append(("Longer gap",f"{gap} days since the last entry. Recorded days were {gap_text(usual)} apart on average."))

    end = min(today,days[-1]+timedelta(days=1))
    middle = end-timedelta(days=30)
    start = middle-timedelta(days=30)
    if first <= start and len(records)>=3:
        before = [d for d in records if start<=d<middle]
        recent = [d for d in records if middle<=d<end]
        def total(dates,index):
            amounts = [records[d][index] for d in dates if records[d][index] is not None]
            return int(sum(amounts)) if amounts else None
        a,b = sum(records[d][0] for d in recent),sum(records[d][0] for d in before)
        period = f"{middle:%b %d} to {end-timedelta(days=1):%b %d}"
        if a != b and len(before)+len(recent)>=3:
            direction = "more" if a>b else "fewer"
            delta = f" ({abs(a-b)/b:.0%} {direction})" if b and abs(a-b)/b>=0.01 else ""
            notes.append(("Consistency",f"{period} had {a} recorded events versus {b} in the previous 30 days{delta}."))
        money, old_money = total(recent,2), total(before,2)
        time, old_time = total(recent,1), total(before,1)
        if money is not None and old_money is not None and money!=old_money:
            notes.append(("Earnings",f"{period} had {dollars(money)} logged, {change(money,old_money,dollars)} than the previous 30 days."))
        if time is not None and old_time is not None and time!=old_time:
            notes.append(("Linked time",f"{period} had {span(time)} linked, {change(time,old_time,span)} than the previous 30 days."))
        if len(before)>=3 and len(recent)>=3:
            old,new = average(before),average(recent)
            if round(old,1)!=round(new,1):
                notes.append(("Routine",f"Recorded days averaged {gap_text(new)} apart from {period}, compared with {gap_text(old)} in the previous 30 days."))

    weekdays = Counter()
    months = Counter()
    for day,values in records.items():
        weekdays[day.weekday()] += values[0]
        if day.month != first.month or first.day==1:
            if (day.year, day.month) < (today.year,today.month):
                months[day.month] += values[0]
    if len(records)>=3:
        top = max(weekdays.values())
        leaders = [day_name[i] for i in sorted(weekdays) if weekdays[i]==top]
        if len(leaders)==1:
            notes.append(("Weekday pattern",f"{top} of {sum(weekdays.values())} events fell on {leaders[0]}s."))
    if len(months)>=2 and len(set(months.values()))>1:
        high,low = max(months,key=months.get),min(months,key=months.get)
        notes.append(("Monthly pattern",f"{month_name[high]} had {months[high]} entries compared with {months[low]} in {month_name[low]}."))
    linked = sum(int(v[1] or 0) for v in records.values())
    if linked>=28800 and not any(title=="Linked time" for title,_ in notes):
        shifts,remaining = divmod(linked,28800)
        extra = f" plus {span(remaining)}" if remaining else ""
        notes.append(("Linked time",f"Your linked timers add up to {shifts} eight-hour day{'s' if shifts!=1 else ''}{extra}."))
    return notes


def history_window(today, period):
    """Adjacent three-month windows anchored to tomorrow (exclusive)."""
    from calendar import monthrange
    anchor = today + timedelta(days=1)

    def boundary(back):
        year, month = divmod(anchor.year*12+anchor.month-1-3*back,12)
        return date(year,month+1,min(anchor.day,monthrange(year,month+1)[1]))

    return boundary(period+1), boundary(period)


def history_rows(db, edges, names, number):
    """Group by local date in PostgreSQL. Return names once and details for one day."""
    utc = [datetime.fromtimestamp(t/1000, UTC).replace(tzinfo=None) for t in edges]
    rows = db.execute("""
        WITH bounds AS (SELECT ?::timestamp[] AS edge),
        sessions AS (
            SELECT coalesce(l.activity,l.color) AS name, c.hex_code AS ink,
                   l.timestamp AS finish,l.timestamp-l.duration*interval '1 second' AS started
            FROM logs l LEFT JOIN color_maps c ON c.owner_id=l.owner_id AND c.color=l.color
            WHERE l.owner_id=? AND l.timestamp>? AND l.duration>0
              AND l.timestamp-l.duration*interval '1 second'<?
        ), daily AS (
            SELECT n,name,max(ink) AS ink,round(sum(extract(epoch FROM
                least(finish,edge[n+1])-greatest(started,edge[n]))))::bigint AS seconds
            FROM sessions CROSS JOIN bounds CROSS JOIN LATERAL
                generate_series(greatest(1,width_bucket(started,edge)),
                                least(array_length(edge,1)-1,width_bucket(finish,edge))) AS n
            WHERE started<edge[n+1] AND finish>edge[n]
            GROUP BY n,name
        )
        SELECT n,name,max(ink),count(*),sum(seconds)
        FROM daily GROUP BY GROUPING SETS ((n),(name),(n,name))
        HAVING grouping(n)=1 OR grouping(name)=1 OR n=? OR name=ANY(?)
        ORDER BY name
    """,(utc,g.uid,utc[0],utc[-1],number,names))
    timers, values, details = {}, Counter(), []
    durations = {name:{} for name in names}
    for n,name,ink,count,seconds in rows:
        if n is None:
            timers[name] = ink
        elif name is None:
            values[n] = count
        elif name in durations:
            durations[name][n] = int(seconds)
        elif n==number:
            details.append((name+" · Timer",span(int(seconds))))
    missing = [name for name in names if name not in timers]
    if missing:
        # Keep selected timers through empty windows without loading older sessions.
        for row in db.execute("""
            SELECT DISTINCT coalesce(activity,color) FROM logs
            WHERE owner_id=? AND duration>0 AND coalesce(activity,color)=ANY(?)
            """, (g.uid, missing)):
            timers[row[0]] = None
    return timers,values,details,durations


def history_chart(days, values, mode, color, title):
    peak = max(values.values(),default=0)
    cells = []
    for i,day in enumerate(days):
        value = values.get(i+1,0)
        if mode in ("count","all"):
            unit = ("activity" if value==1 else "activities") if mode=="all" else ("event" if value==1 else "events")
            caption = f"{value} {unit}"
            level = min(value,4)
        else:
            caption = (span if mode=="time" else dollars)(value)
            level = (4*value+peak-1)//peak if value else 0
        cells.append((day,level,caption))
    return dict(title=title, mode=mode, color=color, cells=cells,
                peak=(dollars if mode=="earnings" else span)(peak))


@bp.get("/year")
def year():
    if "tz" not in request.args and "offset" not in request.args:
        return render_template("insights.html",locating=True)
    now = datetime.now(g.zone)
    today = now.date()
    period = request.args.get("period",0,type=int)
    if not 0 <= period <= (today.year-1900)*4:
        abort(400)
    start,stop = history_window(today,period)
    days = [start+timedelta(days=i) for i in range((stop-start).days)]
    edges = [midnight(d) for d in days+[stop]]
    number = request.args.get("day",0,type=int)
    if not 0 <= number <= len(days):
        abort(400)
    selected = days[number-1] if number else None
    page = max(1,min(100000,request.args.get("page",1,type=int)))
    picks = list(dict.fromkeys(request.args.getlist("pick")+
        ["t:"+v for v in request.args.getlist("timer")]+
        ["d:"+v for v in request.args.getlist("dot")]))
    names = [key[2:] for key in picks if key.startswith("t:")]
    ids = [int(key[2:]) for key in picks if re.fullmatch(r"d:[0-9]{1,18}",key)]
    modes, entries, findings, summary, charts = {}, [], [], [], []
    color = "#29965b"
    with closing(connect()) as db, db:
        dots = db.execute("""SELECT id,name,color,archived FROM dots WHERE owner=?
            AND (id=ANY(?) OR EXISTS (SELECT 1 FROM events WHERE dot=dots.id AND occurred>=? AND occurred<?))
            ORDER BY archived,lower(name),id""",(g.uid,ids,edges[0],edges[-1])).fetchall()
        timers,values,details,durations = history_rows(db,edges,names,0 if picks else number)
        choices = {}
        for name,ink in timers.items():
            match = re.search(r"#[a-fA-F0-9]{6}",ink or "")
            choices["t:"+name] = (name+" · Timer",match.group() if match else "#5181c4")
        for item in dots:
            ink = item["color"] if item["color"] in COLORS else "#99e1c6"
            label = item["name"]+" · Dot"+(" (archived)" if item["archived"] else "")
            choices["d:"+str(item["id"])] = (label,ink)
        if any(key not in choices for key in picks):
            abort(404)
        dot = next((d for d in dots if len(picks)==1 and d["id"] in ids),None)
        if len(picks)>1:
            counts = {ident:{} for ident in ids}
            if ids:
                for ident,n,count in db.execute("""
                    SELECT dot,width_bucket(occurred,?::bigint[]),count(*)
                    FROM events JOIN dots ON dots.id=events.dot
                    WHERE owner=? AND dot=ANY(?) AND occurred>=? AND occurred<?
                    GROUP BY 1,2
                """,(edges,g.uid,ids,edges[0],edges[-1])):
                    counts[ident][n] = count
            mode = "compare"
            for key in picks:
                label,ink = choices[key]
                is_timer = key.startswith("t:")
                series = durations[key[2:]] if is_timer else counts[int(key[2:])]
                chart = history_chart(days,series,"time" if is_timer else "count",ink,label)
                charts.append(chart)
                if selected:
                    details.append((label,chart["cells"][number-1][2]))
        elif dot:
            dot_id = dot["id"]
            color = choices[picks[0]][1]
            totals = year_totals(db,dot_id,edges)
            entries = day_entries(db,dot_id,selected,page) if selected else []
            findings = discoveries(days,totals,today)
            modes = {"count":("Occurrences",0,str)}
            if any(v[1] is not None for v in totals.values()):
                modes["time"] = ("Linked time",1,span)
            if any(v[2] is not None for v in totals.values()):
                modes["earnings"] = ("Earnings",2,dollars)
            mode = request.args.get("mode","count")
            if mode not in modes:
                mode = "count"
            index = modes[mode][1]
            values = {n:int(v[index]) for n,v in totals.items() if v[index] is not None}
            summary = [(label,fmt(int(sum(v[i] or 0 for v in totals.values()))))
                       for label,i,fmt in modes.values()]
            summary.append(("Days recorded",len(totals)))
        elif names:
            mode = "time"
            values = durations[names[0]]
            color = choices[picks[0]][1]
            if number in values:
                details.append((names[0]+" · Timer",span(values[number])))
        else:
            mode = "all"
            for n,count in db.execute("""
                SELECT width_bucket(occurred,?::bigint[]),count(DISTINCT dot)
                FROM events JOIN dots ON dots.id=events.dot
                WHERE owner=? AND occurred>=? AND occurred<? GROUP BY 1
            """,(edges,g.uid,edges[0],edges[-1])):
                values[n] += count
            if selected:
                for name,count in db.execute("""
                    SELECT name,count(*) FROM events JOIN dots ON dots.id=events.dot
                    WHERE owner=? AND occurred>=? AND occurred<? GROUP BY dots.id,name ORDER BY name
                """,(g.uid,edges[number-1],edges[number])):
                    details.append((name+" · Dot",f"{count} event"+("s" if count!=1 else "")))
    if not charts:
        title = dot["name"] if dot else names[0] if names else "All activities"
        charts.append(history_chart(days,values,mode,color,title))
    months = []
    for i,day in enumerate(days):
        column = (start.weekday()+i)//7+1
        if (not i or day.day==1) and (stop-day).days>=5:
            if months and column-months[-1][1]<2:
                months.pop()
            months.append((day.strftime("%b"),column))
    return render_template("insights.html",annual=True,now=now,dot=dot,choices=choices,picks=picks,
        charts=charts,color=color,selected=selected,number=number,details=details,
        months=months,columns=column,start=start,end=days[-1],period=period,
        modes=modes,mode=mode,entries=entries,page=page,findings=findings,summary=summary)
