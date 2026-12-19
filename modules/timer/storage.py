"""Allocate timer keys with PostgreSQL sequences under the existing owner lock."""
from sqlalchemy.dialects.postgresql import insert
from models import db


def insert_timer(model, **values):
    # Old explicitly assigned positive IDs can be ahead of the sequence.
    # Retry only primary-key collisions, never a conflict on another constraint.
    statement = (insert(model).values(**values)
                 .on_conflict_do_nothing(index_elements=[model.id]).returning(model))
    for _ in range(32):
        row = db.session.scalar(statement)
        if row is not None:
            return row
    raise RuntimeError("Timer sequence is behind existing IDs. Check sequence alignment.")
