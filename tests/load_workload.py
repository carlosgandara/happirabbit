"""Same isolated workload for both source trees. Invoked by performance_report.py."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from time import perf_counter
from unittest.mock import patch
import json
import re
import sys

# Use the selected application tree with the same trusted disposable test harness.
sys.path.insert(0, str(Path.cwd()))
from support import Case, app, engine, isolated
from sqlalchemy import event
from sqlalchemy.engine import make_url


def sizes():
    with engine.connect() as conn:
        return conn.exec_driver_sql("""
            SELECT sum(pg_total_relation_size(oid)),sum(pg_indexes_size(oid))
            FROM pg_class WHERE relnamespace='public'::regnamespace AND relkind='r'
        """).one()


def prepare(i):
    case = Case()
    case.client = app.test_client()
    case.register(f"workload-{i}@example.invalid")
    for path, data in [
        ("/food/foods", dict(name="Oats", calories="220")),
        ("/gym/exercises", dict(name="Bench", kind="weight")),
        ("/weekly/week", dict(name="Walk", unit="visits", target="100")),
    ]:
        form = case.rendered_fields(path, "create")
        case.assertEqual(case.client.post(path, data=dict(form, **data)).status_code, 303)
    return case


def exercise(case, barrier):
    durations, failures = [], []
    request = case.client.open

    def measured(*args, **kwargs):
        start = perf_counter()
        response = request(*args, **kwargs)
        durations.append((perf_counter() - start) * 1000)
        if response.status_code not in (200, 204, 303):
            failures.append(response.status_code)
        return response

    case.client.open = measured
    try:
        barrier.wait(timeout=30)
        timer = case.json_post("/start", color="blue")
        if timer.status_code == 200:
            started = timer.json["start_time"]
        else:
            started = None
        page = case.client.get("/timer")
        token = re.search(r'name="event-page" content="([^"]+)', page.text)[1]
        if 'id="control-names"' in page.text:
            events = [{"action":"Active", "seconds":15} for _ in range(4)]
            events.extend([{"action":"Button"}] * 2)
            case.json_post("/interaction", page=token, events=events)
        for path, fields in [("/food/", {}), ("/gym/", dict(reps="10",sets="1",weight="30")),
                             ("/weekly/", dict(amount="1"))]:
            form = dict(case.rendered_fields(path, "log"), **fields)
            for _ in range(2):
                case.assertEqual(case.client.post(path, data=form).status_code, 303)
        for path in ("/dots/", "/reminders/", "/forgetful/"):
            case.assertEqual(case.client.get(path).status_code, 200)
        if started is not None:
            case.json_post("/stop", color="blue", start_time=started)
        return durations, failures
    finally:
        case.client.open = request


def run():
    if engine.url != make_url(isolated.url) or engine.url.host != "127.0.0.1":
        raise RuntimeError("Disposable PostgreSQL required")
    # Fixture setup only. Do not include hashing or email in authenticated request timings.
    import bcrypt
    real_salt = bcrypt.gensalt
    with patch("auth.throttle"), patch("auth.bcrypt.gensalt",side_effect=lambda: real_salt(4)):
        clients = [prepare(i) for i in range(50)]
    queries, writes = [], []
    def capture(conn, cursor, statement, params, context, many):
        queries.append(1)
        if statement.lstrip().split(None,1)[0].upper() in {"INSERT","UPDATE","DELETE","MERGE"}:
            writes.append(max(cursor.rowcount,0))

    # Feature modules use raw DBAPI cursors outside SQLAlchemy's statement hooks.
    from modules.storage import Postgres
    raw_execute = Postgres.execute
    def tracked(self, sql, args=()):
        cur = raw_execute(self, sql, args)
        capture(None, cur, sql, args, None, False)
        return cur

    event.listen(engine, "after_cursor_execute",capture)
    try:
        for _ in range(5):
            clients[0].assertEqual(app.test_client().get("/status").status_code,503)
    finally:
        event.remove(engine, "after_cursor_execute",capture)
    metrics = {"idle_sql":len(queries),"errors":0,"duplicates":0}
    with engine.begin() as conn:
        conn.exec_driver_sql("TRUNCATE admin_activity, error_diagnostics")
    before, indexes = sizes()
    cohorts = {1:20, 10:2, 50:1}
    for n, repeats in cohorts.items():
        queries.clear()
        writes.clear()
        durations = []
        event.listen(engine, "after_cursor_execute",capture)
        try:
            with patch.object(Postgres,"execute",tracked), ThreadPoolExecutor(max_workers=n) as pool:
                for _ in range(repeats):
                    barrier = Barrier(n)
                    for times, failures in pool.map(lambda case: exercise(case,barrier),clients[:n]):
                        durations.extend(times)
                        metrics["errors"] += len(failures)
        finally:
            event.remove(engine, "after_cursor_execute",capture)
        metrics[f"requests_{n}"] = len(durations)
        metrics[f"sql_{n}"] = len(queries)
        metrics[f"write_rows_{n}"] = sum(writes)
        metrics[f"write_statements_{n}"] = len(writes)
        metrics[f"p95_ms_{n}"] = round(sorted(durations)[(95*len(durations)-1)//100],2)
    after, final_indexes = sizes()
    metrics.update(storage_bytes=int(after-before),index_bytes=int(final_indexes-indexes))
    with engine.connect() as conn:
        metrics["missing"] = 0
        for source, owner in (("logs","owner_id"),("food_entries","owner"),("gym_sets","owner"),
                              ("(weekly_logs JOIN goals ON goals.id=weekly_logs.goal)","owner")):
            rows = conn.exec_driver_sql(f"""SELECT users.email, count({owner})
                FROM users LEFT JOIN {source} ON {owner}=users.id GROUP BY users.email""").all()
            if len(rows) != len(clients):
                raise RuntimeError("Account population changed")
            for email, count in rows:
                i = int(email.split("@")[0].split("-")[1])
                expected = sum(count for n, count in cohorts.items() if i < n)
                metrics["duplicates"] += max(0,count-expected)
                metrics["missing"] += max(0,expected-count)
        metrics["diagnostics"] = conn.exec_driver_sql("SELECT count(*) FROM error_diagnostics").scalar()
        metrics["time_rows"] = conn.exec_driver_sql(
            "SELECT count(*) FROM admin_activity WHERE kind='time'").scalar()
        metrics["activity_rows"] = conn.exec_driver_sql("SELECT count(*) FROM admin_activity").scalar()
    return metrics


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(json.dumps(run()),encoding="utf8")
