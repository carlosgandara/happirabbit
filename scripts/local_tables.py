"""Windows local setup only. Never consume DATABASE_URL or remote credentials."""
import os
from sqlalchemy import create_engine, URL
from models import db
import modules.admin.models
from modules.schema import SCHEMA
from modules.table_setup import apply_tables


def main():
    url = URL.create("postgresql+psycopg2", username="postgres", host="127.0.0.1", port=5432,
                     database="happirabbit_local", password=os.environ.pop("LOCAL_SETUP_PASSWORD"))
    engine = create_engine(url, connect_args={"options": "-csearch_path=happi"})
    with engine.begin() as conn:
        target = conn.exec_driver_sql("SELECT current_database(), current_schema(), host(inet_server_addr())").one()
        if tuple(target) != ("happirabbit_local", "happi", "127.0.0.1"):
            raise RuntimeError("Unexpected local database target")
        apply_tables(conn, SCHEMA, db.metadata, enabled=True, local_setup=True)
    engine.dispose()


if __name__ == "__main__":
    main()
