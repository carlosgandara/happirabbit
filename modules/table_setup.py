"""Apply only numbered, additive table migrations to verified application storage."""
import hashlib
from pathlib import Path
import re

from sqlalchemy import inspect, text

ROOT = Path(__file__).resolve().parents[1] / "migrations"
FILES = sorted(ROOT.glob("[0-9][0-9][0-9]_*.sql"))
if not {"002_rabbitfood.sql", "003_forgetful.sql", "004_gym.sql", "005_activity_archives.sql", "007_consent_receipts.sql", "008_saved_people.sql", "009_weekly_plans.sql", "010_reminder_icons.sql", "011_dot_checklists.sql", "012_timer_preferences.sql", "013_timer_dots.sql", "014_dot_rates.sql"} <= {p.name for p in FILES}:
    raise RuntimeError("Missing packaged table migrations")

# Existing installations require owner-managed indexes, never DDL during web startup.
RESOURCE_INDEXES = (ROOT / "006_resource_indexes.sql").read_text(encoding="utf8")
MIGRATIONS = {p.stem: p.read_text(encoding="utf8") for p in FILES if p.name != "006_resource_indexes.sql"}
LEDGER = "happi_table_versions"


def definitions(sql):
    return {name: dict(re.findall(r"(?:^|,)\s*(\w+)\s+(INTEGER|TEXT|BIGINT|TIMESTAMP)\b", body))
            for name, body in re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?(\w+)\((.*?)\);", sql, re.S)}


def check_columns(inspector, tables):
    for name, columns in tables.items():
        actual = {c["name"]: c for c in inspector.get_columns(name)}
        if set(columns) - actual.keys():
            raise RuntimeError("Missing required columns in " + name)
        for column, expected in columns.items():
            if str(actual[column]["type"]).split("(")[0] != expected:
                raise RuntimeError(f"Incompatible type for {name}.{column}")


def execute_sql(conn, sql):
    auto = "SERIAL" if conn.dialect.name == "postgresql" else "INTEGER"
    for statement in sql.split(";"):
        if statement.strip():
            suffix = "" if auto == "SERIAL" else " AUTOINCREMENT"
            conn.exec_driver_sql(statement.replace(" id INTEGER PRIMARY KEY", f" id {auto} PRIMARY KEY{suffix}"))


def apply_tables(conn, baseline, metadata, *, enabled=False, local_setup=False):
    postgres = conn.dialect.name == "postgresql"
    if enabled and postgres:
        conn.exec_driver_sql("SELECT pg_advisory_xact_lock(482373019)")
    inspector = inspect(conn)
    existing = set(inspector.get_table_names())
    missing = (set(metadata.tables) | set(definitions(baseline))) - existing
    if missing:
        raise RuntimeError("Incomplete baseline. Missing tables: " + ", ".join(sorted(missing)))
    for table in metadata.sorted_tables:
        if set(table.c.keys()) - {c["name"] for c in inspector.get_columns(table.name)}:
            raise RuntimeError("Unexpected columns in " + table.name)
    check_columns(inspector, definitions(baseline))

    recorded = {}
    if LEDGER in existing:
        recorded = dict(conn.exec_driver_sql("SELECT version, checksum FROM happi_table_versions").all())
    elif enabled:
        conn.exec_driver_sql("CREATE TABLE IF NOT EXISTS happi_table_versions "
                             "(version TEXT PRIMARY KEY, checksum TEXT NOT NULL)")
        if local_setup:
            conn.exec_driver_sql("GRANT SELECT ON happi_table_versions TO happirabbit_local_app")

    receipt_table = "consent_receipts"
    if receipt_table in existing:
        columns = {c["name"] for c in inspector.get_columns(receipt_table)}
        if {"user_id", "account_id", "accepted_at", "device_expires", "expires", "closed_at"} <= columns:
            receipt_table = "encrypted_consent_receipts"

    for version, sql in MIGRATIONS.items():
        if version == "007_consent_receipts":
            sql = sql.replace("consent_receipts", receipt_table)
        tables = definitions(sql)
        checksum = hashlib.sha256(sql.encode()).hexdigest()
        if not tables or (version in recorded and recorded[version] != checksum):
            raise RuntimeError("Invalid or modified table migration: " + version)
        missing = set(tables) - existing
        if missing:
            if version in recorded or missing != set(tables):
                raise RuntimeError("Previously installed or partial migration. Check backup: " + version)
            if not enabled:
                raise RuntimeError("Pending table migration requires owner setup: " + version)
            statements = [s.strip() for s in sql.split(";") if s.strip()]
            if not all(s.startswith(("CREATE TABLE IF NOT EXISTS ", "CREATE INDEX IF NOT EXISTS "))
                       for s in statements):
                raise RuntimeError("Only new tables and their indexes are supported")
            execute_sql(conn, sql)
            inspector = inspect(conn)
            existing = set(inspector.get_table_names())
            if local_setup:
                for table in tables:
                    conn.exec_driver_sql(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO happirabbit_local_app")
                    if "id" in tables[table]:
                        conn.exec_driver_sql(f"GRANT USAGE, SELECT ON SEQUENCE {table}_id_seq TO happirabbit_local_app")
        check_columns(inspector, tables)
        if enabled and version not in recorded:
            conn.execute(text("INSERT INTO happi_table_versions(version,checksum) VALUES (:v,:c)"),
                         {"v": version, "c": checksum})
    return receipt_table
