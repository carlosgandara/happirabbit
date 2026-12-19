"""Project active schedules only for the requested month or year."""
import calendar
from contextlib import closing
from datetime import date, timedelta
from flask import abort, g, render_template, request
from modules.storage import connect
from .manage import clock, following, midnight, moment


def calendar_page():
    today = moment(clock()).date()
    try:
        day = date.fromisoformat(request.args.get("day", today.isoformat()))
    except ValueError:
        abort(400, "Choose a valid date.")
    if not 2000 <= day.year <= 2200:
        abort(400, "Choose a year from 2000 to 2200.")
    yearly = request.args.get("view") == "year"
    first = day.replace(month=1 if yearly else day.month, day=1)
    last = date(day.year, 12, 31) if yearly else day.replace(day=calendar.monthrange(day.year, day.month)[1])
    start, stop = midnight(first), midnight(last + timedelta(days=1))
    dots, entries = {}, []

    def mark(stamp, row, status):
        local = moment(stamp)
        icon = row["icon"] or "bell"
        markers = dots.setdefault(local.date(), [])
        markers.append(icon)
        if local.date() == day:
            entries.append((stamp, row["name"], status, icon))

    with closing(connect()) as db, db:
        schedules = db.execute("""SELECT name,zone,anchor,due,scheduled,cadence,days,i.icon FROM reminders LEFT JOIN reminder_icons i ON i.reminder=reminders.id
            WHERE owner=? AND state='active' AND due < ? AND (due>=? OR cadence!='never')
            ORDER BY due,id LIMIT 501""", (g.uid,stop,start)).fetchall()
        history = db.execute("""SELECT e.scheduled,r.name,e.outcome,i.icon FROM reminder_events e
            JOIN reminders r ON r.id=e.reminder LEFT JOIN reminder_icons i ON i.reminder=r.id WHERE r.owner=? AND e.scheduled>=? AND e.scheduled<?
            ORDER BY e.scheduled,e.id LIMIT 5001""", (g.uid,start,stop)).fetchall()
    for event in history[:5000]:
        mark(event["scheduled"], event, event["outcome"])
    for row in schedules[:500]:
        due = row["due"]
        if due >= start:
            mark(due, row, "")
        after = max(start-1, due, row["scheduled"], midnight(today)-1)
        while after < stop:
            after = following(row, after)
            if after is None or after >= stop:
                break
            mark(after, row, "")
    months = [(calendar.month_name[m], calendar.Calendar().monthdatescalendar(day.year, m), m)
              for m in (range(1,13) if yearly else [day.month])]
    return render_template("reminders/calendar.html", mode="Calendar", day=day, today=today,
        yearly=yearly, months=months, dots=dots, entries=sorted(entries),
        before=first-timedelta(days=1), after=last+timedelta(days=1),
        limited=len(schedules)>500 or len(history)>5000)
