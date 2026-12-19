import unittest
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import TimeoutError
from support import Case, engine, isolated


@unittest.skipUnless(isolated.cluster, "Requires disposable PostgreSQL")
class Recovery(Case):
    def test_dump_and_restore(self):
        self.register(self.email)
        self.post("/dots/dots", action="create", name="Restore sample", color="#99e1c6")
        path = str(isolated.root / "fixture.dump")
        tool = isolated.cluster.tool
        tool("pg_dump", "-Fc", "-d", "postgres", "-f", path)
        tool("createdb", "-T", "template0", "recovery")
        tool("pg_restore", "--exit-on-error", "--single-transaction", "--no-owner",
             "--no-privileges", "-d", "recovery", path)
        restored = create_engine(engine.url.set(database="recovery"))
        try:
            with engine.connect() as source, restored.connect() as copy:
                tables = inspect(source).get_table_names()
                self.assertEqual(sorted(tables), sorted(inspect(copy).get_table_names()))
                for table in tables:
                    name = engine.dialect.identifier_preparer.quote(table)
                    sql = f"SELECT md5(row_to_json(t)::text) FROM {name} t ORDER BY 1"
                    self.assertEqual(source.exec_driver_sql(sql).all(), copy.exec_driver_sql(sql).all(), table)
                for table in ("dots", "consent_receipts"):
                    self.assertEqual(copy.exec_driver_sql("SELECT count(*) FROM " + table).scalar(), 1)
        finally:
            restored.dispose()

    def test_pool_recovers_after_timeout_and_rollback(self):
        pool = create_engine(engine.url, pool_size=1, max_overflow=0, pool_timeout=0.1)
        try:
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                with pool.begin() as conn:
                    conn.exec_driver_sql("CREATE TEMP TABLE unfinished(id int)")
                    with self.assertRaises(TimeoutError):
                        with pool.connect():
                            self.fail("Pool exceeded its limit")
                    raise RuntimeError("interrupted")
            with pool.connect() as conn:
                self.assertIsNone(conn.exec_driver_sql("SELECT to_regclass('unfinished')").scalar())
        finally:
            pool.dispose()
