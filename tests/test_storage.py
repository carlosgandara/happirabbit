"""Check PostgreSQL plans on populated data and reject duplicated plain indexes."""
from support import Case, engine


class Storage(Case):
    def test_recent_log_plan(self):
        with engine.connect() as conn:
            conn.exec_driver_sql("""INSERT INTO users(email,password_hash,verified)
                SELECT 'plan-'||i||'@example.invalid','unused',true FROM generate_series(1,100) i""")
            conn.exec_driver_sql("""INSERT INTO logs(owner_id,color,activity,duration,timestamp)
                SELECT id,'blue','Read',60,now()-i*interval '1 minute'
                FROM users CROSS JOIN generate_series(1,100) i""")
            conn.exec_driver_sql("ANALYZE logs")
            owner = conn.exec_driver_sql("SELECT min(id) FROM users").scalar()
            plan = conn.exec_driver_sql("""EXPLAIN (FORMAT JSON) SELECT * FROM logs
                WHERE owner_id=%s ORDER BY timestamp DESC LIMIT 10""",(owner,)).scalar()
            self.assertIn("ix_logs_owner_timestamp",str(plan))

    def test_no_duplicate_indexes(self):
        with engine.connect() as conn:
            duplicates=conn.exec_driver_sql("""
                SELECT array_agg(i.indexrelid::regclass::text)
                FROM pg_index i JOIN pg_class c ON c.oid=i.indexrelid
                WHERE c.relnamespace='public'::regnamespace AND i.indisvalid
                GROUP BY indrelid, c.relam, indkey, indclass, indcollation, indoption,
                         indnkeyatts, indexprs::text, indpred::text
                HAVING count(*)>1
            """).all()
            self.assertEqual(duplicates,[])
