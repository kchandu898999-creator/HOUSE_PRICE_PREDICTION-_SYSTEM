# models.py - Database models for User, Feedback, and Prediction
# Uses Flask-SQLAlchemy for ORM

from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

# Initialize SQLAlchemy (db object is bound in app.py)
db = SQLAlchemy()


class User(UserMixin, db.Model):
    """
    User table: stores registered users with hashed password and profile photo.
    """
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), nullable=False, unique=True)
    email = db.Column(db.String(120), nullable=False, unique=True)
    password = db.Column(db.String(255), nullable=False)  # Stored as hashed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships: one user has many feedbacks and predictions
    feedbacks = db.relationship('Feedback', backref='user', lazy=True)
    predictions = db.relationship('Prediction', backref='user', lazy=True)
    reset_tokens = db.relationship('PasswordResetToken', backref='user', lazy=True)


class Feedback(db.Model):
    """
    Feedback table: stores user feedback with user_id and timestamp.
    """
    __tablename__ = 'feedback'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    feedback = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)


class Prediction(db.Model):
    """
    Prediction table: stores prediction history (input_data, predicted_price, timestamp).
    """
    __tablename__ = 'predictions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    input_data = db.Column(db.Text, nullable=False)  # JSON string of form inputs
    predicted_price = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)


class PasswordResetToken(db.Model):
    """
    Password reset tokens for forgot-password flow (simple implementation).
    """
    __tablename__ = 'password_reset_tokens'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    token = db.Column(db.String(100), nullable=False, unique=True)
    expires_at = db.Column(db.DateTime, nullable=False)
