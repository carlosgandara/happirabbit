"""One schema. Never seed or upgrade an unknown database during production boot."""
from pathlib import Path
from sqlalchemy import inspect,text
from models import db
from modules.table_setup import RESOURCE_INDEXES, apply_tables, execute_sql

SCHEMA="""
CREATE TABLE attempts(bucket TEXT PRIMARY KEY, hits INTEGER NOT NULL, expires BIGINT NOT NULL);
CREATE TABLE goals(
 id INTEGER PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 name TEXT NOT NULL, unit TEXT NOT NULL, target BIGINT NOT NULL CHECK(target>0),
 start TEXT NOT NULL, repeats INTEGER NOT NULL, until_day TEXT, archived TEXT,
 color TEXT NOT NULL DEFAULT '', position INTEGER NOT NULL DEFAULT 0);
CREATE TABLE schedules(goal INTEGER PRIMARY KEY REFERENCES goals(id) ON DELETE CASCADE, weekdays TEXT NOT NULL);
CREATE TABLE weekly_logs(
 id INTEGER PRIMARY KEY, goal INTEGER NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
 day TEXT NOT NULL, amount BIGINT NOT NULL CHECK(amount>0), performed_day TEXT,
 created TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX goal_owner ON goals(owner,start);
CREATE INDEX goal_day ON weekly_logs(goal,day);
CREATE TABLE dots(
 id INTEGER PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 name TEXT NOT NULL, color TEXT NOT NULL, archived INTEGER NOT NULL DEFAULT 0);
CREATE TABLE events(
 id INTEGER PRIMARY KEY, dot INTEGER NOT NULL REFERENCES dots(id) ON DELETE CASCADE,
 occurred BIGINT NOT NULL, receipt TEXT UNIQUE NOT NULL);
CREATE INDEX dot_owner ON dots(owner,archived,id);
CREATE INDEX event_time ON events(dot,occurred,id);
CREATE TABLE reminders(
 id INTEGER PRIMARY KEY, owner INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 name TEXT NOT NULL, anchor TEXT NOT NULL, zone TEXT NOT NULL, cadence TEXT NOT NULL,
 days INTEGER NOT NULL, scheduled BIGINT NOT NULL, due BIGINT NOT NULL,
 state TEXT NOT NULL DEFAULT 'active', notified INTEGER NOT NULL DEFAULT 0,
 retry BIGINT NOT NULL DEFAULT 0, revision INTEGER NOT NULL DEFAULT 1);
CREATE TABLE reminder_events(
 id INTEGER PRIMARY KEY, reminder INTEGER NOT NULL REFERENCES reminders(id) ON DELETE CASCADE,
 occurred BIGINT NOT NULL, outcome TEXT NOT NULL, scheduled BIGINT NOT NULL);
CREATE INDEX reminder_owner ON reminders(owner,state,due);
CREATE INDEX delivery_due ON reminders(state,due,retry);
CREATE INDEX reminder_event_time ON reminder_events(reminder,occurred,id);
"""
def check_or_initialize(app):
    engine=db.engine
    initialize=app.config["INITIALIZE_DATABASE"]
    if app.config["REQUIRE_EXISTING_DATABASE"] and (initialize or not app.config["DATABASE_URL"]):
        raise RuntimeError("Require existing storage and disable initialization")
    if engine.dialect.name=="sqlite" and not initialize and engine.url.database!=":memory:" and not Path(engine.url.database).is_file():
        raise RuntimeError("Database missing")
    with engine.begin() as conn:
        if initialize:
            if inspect(conn).get_table_names():
                raise RuntimeError("Initialization requires an empty database")
            db.metadata.create_all(conn)
            execute_sql(conn, SCHEMA)
        enabled = initialize or app.config.get("AUTO_CREATE_TABLES", False)
        if enabled and not initialize:
            if engine.dialect.name != "postgresql" or not app.config["REQUIRE_EXISTING_DATABASE"]:
                raise RuntimeError("Automatic setup requires verified existing PostgreSQL storage")
        app.extensions["receipt_table"] = apply_tables(conn, SCHEMA, db.metadata, enabled=enabled)
        if initialize:
            execute_sql(conn, RESOURCE_INDEXES)


def delete_owned(uid):
    for table in ("goals","dots","reminders","food_entries","foods","saved_items","gym_sets","gym_exercises"):
        db.session.execute(text(f"DELETE FROM {table} WHERE owner=:uid"),{"uid":uid})
