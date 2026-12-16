from datetime import datetime, time, date, timedelta
from flask import abort, g, request


def moment(stamp):
    return datetime.fromtimestamp(stamp/1000, g.zone)


def midnight(day):
    return int(datetime.combine(day,time.min,g.zone).timestamp()*1000)


def local_date(now):
    try:
        value = datetime.strptime(request.form.get("when",""),"%Y-%m-%dT%H:%M")
        instant = value.replace(tzinfo=g.zone)
        stamp = int(instant.timestamp()*1000)
        if value.year < 1900 or stamp > now.timestamp()*1000 or moment(stamp).replace(tzinfo=None)!=value:
            abort(400,"Choose a valid local time up to now.")
        return stamp
    except (ValueError, OverflowError, OSError):
        abort(400, "Choose a valid date and time.")


def selected_week(today):
    try:
        day = date.fromisoformat(request.args.get("week", str(today)))
        if day.year < 1900 or day > today:
            abort(400)
        return day - timedelta(days=day.weekday())
    except ValueError:
        abort(400)
