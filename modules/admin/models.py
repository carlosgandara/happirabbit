from models import db

class AdminGrant(db.Model):
    __tablename__="admin_grants"
    user_id=db.Column(db.Integer,db.ForeignKey("users.id",ondelete="CASCADE"),primary_key=True)

class Activity(db.Model):
    __tablename__="admin_activity"
    __table_args__=(db.Index("ix_user_time","user_id","at"),db.Index("ix_kind_time","kind","at"))
    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey("users.id",ondelete="CASCADE"))
    at=db.Column(db.DateTime,nullable=False,index=True)
    kind=db.Column(db.String(16),nullable=False)
    page=db.Column(db.String(80),nullable=False)
    action=db.Column(db.String(96),nullable=False)
    status=db.Column(db.Integer)
    elapsed_ms=db.Column(db.Integer,default=0)
    seconds=db.Column(db.Integer,default=0)
    reference=db.Column(db.String(32),index=True,nullable=False)

class Failure(db.Model):
    __tablename__="error_diagnostics"
    id=db.Column(db.Integer,primary_key=True)
    event_id=db.Column(db.Integer,db.ForeignKey("admin_activity.id",ondelete="CASCADE"),unique=True)
    location=db.Column(db.String(700),nullable=False)
    release=db.Column(db.String(64),nullable=False)
    category=db.Column(db.String(96),nullable=False)
