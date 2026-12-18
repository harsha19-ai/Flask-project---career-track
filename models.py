
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False, unique=True)
    password = db.Column(db.String(255), nullable=False)

    applications = db.relationship(
        "JobApplication",
        back_populates="user",
        cascade="all, delete-orphan"
    )


class JobApplication(db.Model):
    __tablename__ = "job_applications"

    id = db.Column(db.Integer, primary_key=True)
    company = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(50), default="Applied")

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    user = db.relationship(
        "User",
        back_populates="applications"
    )

    interviews = db.relationship(
        "Interview",
        back_populates="application",
        cascade="all, delete-orphan"
    )


class Interview(db.Model):
    __tablename__ = "interviews"

    id = db.Column(db.Integer, primary_key=True)
    interview_date = db.Column(db.String(50))
    interview_type = db.Column(db.String(50))

    application_id = db.Column(
        db.Integer,
        db.ForeignKey("job_applications.id"),
        nullable=False
    )

    application = db.relationship(
        "JobApplication",
        back_populates="interviews"
    )
