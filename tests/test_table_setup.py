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
        from support import engine, isolated
        isolated.cluster.tool("createdb", "-T", "template0", "migration_fixture")
        fixture = create_engine(engine.url.set(database="migration_fixture"))
        try:
            with fixture.begin() as conn:
                with conn.begin_nested() as original:
                    verify_migrations(conn)
                    original.rollback()
                conn.exec_driver_sql("""CREATE TABLE consent_receipts(
                    user_id INTEGER, account_id INTEGER, accepted_at TIMESTAMP,
                    expires TIMESTAMP, device_expires TIMESTAMP, closed_at TIMESTAMP)""")
                conn.exec_driver_sql("INSERT INTO consent_receipts(account_id) VALUES (42)")
                db.metadata.create_all(conn)
                execute_sql(conn, SCHEMA)
                for setup in (True, False):
                    name = apply_tables(conn, SCHEMA, db.metadata, enabled=setup)
                    self.assertEqual(name, "encrypted_consent_receipts")
                self.assertEqual(conn.exec_driver_sql("SELECT account_id FROM consent_receipts").scalar(),42)
        finally:
            fixture.dispose()

    def test_database_configuration(self):
        import support
        from config import database_uri
        for invalid in (None, "", "sqlite://", "mysql://localhost/test"):
            with self.assertRaises(RuntimeError):
                database_uri(invalid)
        self.assertEqual(database_uri(support.isolated.url), support.engine.url)
