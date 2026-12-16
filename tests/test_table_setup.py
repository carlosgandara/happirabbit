"""Exercise the application migration path inside an isolated transaction."""
import unittest
from sqlalchemy import create_engine, inspect
from models import db
import modules.admin.models
from modules.schema import SCHEMA
from modules.table_setup import apply_tables, execute_sql


def verify_migrations(conn):
    def apply():
        apply_tables(conn, SCHEMA, db.metadata, enabled=True)

    with unittest.TestCase().assertRaisesRegex(RuntimeError, "Incomplete baseline"):
        apply()
    assert not inspect(conn).get_table_names()
    db.metadata.create_all(conn)
    execute_sql(conn, SCHEMA)
    with unittest.TestCase().assertRaisesRegex(RuntimeError, "owner setup"):
        apply_tables(conn, SCHEMA, db.metadata)
    apply()
    assert {"foods", "food_entries", "saved_items"} <= set(inspect(conn).get_table_names())
    conn.exec_driver_sql("INSERT INTO users(id,email,password_hash,verified) VALUES(1,'test@example.invalid','unused',TRUE)")
    conn.exec_driver_sql("INSERT INTO foods(owner,name,icon) VALUES(1,'Water','W')")
    apply()
    assert conn.exec_driver_sql("SELECT name,fluid_ml FROM foods").all() == [("Water", None)]
    assert conn.exec_driver_sql("SELECT COUNT(*) FROM happi_table_versions").scalar() >= 2
    with conn.begin_nested() as attempt:
        conn.exec_driver_sql("ALTER TABLE saved_items RENAME COLUMN content TO invalid_content")
        with unittest.TestCase().assertRaisesRegex(RuntimeError, "Missing required"):
            apply()
        attempt.rollback()
    with conn.begin_nested() as attempt:
        conn.exec_driver_sql("ALTER TABLE saved_items RENAME TO temporarily_unavailable")
        with unittest.TestCase().assertRaisesRegex(RuntimeError, "Previously installed"):
            apply()
        assert "saved_items" not in inspect(conn).get_table_names()
        attempt.rollback()
    apply()


class TableSetup(unittest.TestCase):
    def test_table_setup(self):
        engine = create_engine("sqlite://")
        with engine.begin() as conn:
            verify_migrations(conn)
        engine.dispose()
