"""Reuse the application engine for the original parameterized module queries."""
import sqlite3
from flask import abort, g
from models import db

class Connection:
    def __init__(self, connection=None):
        self.conn=connection if connection is not None else db.engine.raw_connection()

    def execute(self,sql,args=()):
        cursor=self.conn.cursor()
        cursor.row_factory=sqlite3.Row
        return cursor.execute(sql,args)

    def __enter__(self):
        return self

    def __exit__(self,kind,*_):
        self.conn.rollback() if kind else self.conn.commit()

    def close(self):
        self.conn.close()

class Postgres(Connection):
    def execute(self,sql,args=()):
        from psycopg2.extras import DictCursor
        cur=self.conn.cursor(cursor_factory=DictCursor)
        cur.execute(sql.replace("?","%s"),args)
        return cur

def connect():
    return Postgres() if db.engine.dialect.name=="postgresql" else Connection()

def lock(conn):
    suffix=" FOR UPDATE" if isinstance(conn,Postgres) else ""
    if not suffix:
        conn.execute("BEGIN IMMEDIATE")
    if not conn.execute("SELECT id FROM users WHERE verified AND id=?"+suffix,(g.uid,)).fetchone():
        abort(403)
