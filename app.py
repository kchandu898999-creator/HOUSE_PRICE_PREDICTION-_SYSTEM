# app.py - Main Flask application for House Price Prediction
# Handles authentication, prediction, feedback, profile, and all routes

import os
import json
import secrets
import shutil
from datetime import datetime, timedelta
from functools import wraps

from flask import Flask, render_template, redirect, url_for, flash, request, abort
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, FloatField, SelectField, IntegerField, BooleanField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, NumberRange
from flask_bcrypt import Bcrypt
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message

from config import (
    SECRET_KEY, SQLALCHEMY_DATABASE_URI, MAX_CONTENT_LENGTH,
    ALLOWED_EXTENSIONS, REMEMBER_COOKIE_DURATION, MAIL_SERVER, MAIL_PORT,
    MAIL_USE_TLS, MAIL_USERNAME, MAIL_PASSWORD, MAIL_DEFAULT_SENDER,
    PASSWORD_RESET_EXPIRY
)
from models import db, User, Feedback, Prediction, PasswordResetToken

# Create Flask app and load config
app = Flask(__name__)
app.config['SECRET_KEY'] = SECRET_KEY
app.config['SQLALCHEMY_DATABASE_URI'] = SQLALCHEMY_DATABASE_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH
app.config['REMEMBER_COOKIE_DURATION'] = REMEMBER_COOKIE_DURATION
app.config['MAIL_SERVER'] = MAIL_SERVER
app.config['MAIL_PORT'] = MAIL_PORT
app.config['MAIL_USE_TLS'] = MAIL_USE_TLS
app.config['MAIL_USERNAME'] = MAIL_USERNAME
app.config['MAIL_PASSWORD'] = MAIL_PASSWORD
app.config['MAIL_DEFAULT_SENDER'] = MAIL_DEFAULT_SENDER

# Initialize extensions
db.init_app(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'
mail = Mail(app)

# ML model and artifacts (loaded lazily)
_ml_model = None
_ml_encoder = None
_ml_features = None
NEIGHBORHOOD_CHOICES = []  # Filled when model loads


def load_ml_artifacts():
    """Load trained model, label encoder, and feature config from ml_artifacts."""
    global _ml_model, _ml_encoder, _ml_features, NEIGHBORHOOD_CHOICES
    if _ml_model is not None:
        return
    import joblib
    base_dir = os.path.abspath(os.path.dirname(__file__))
    model_path = os.path.join(base_dir, 'ml_artifacts', 'model.pkl')
    encoder_path = os.path.join(base_dir, 'ml_artifacts', 'label_encoder.pkl')
    features_path = os.path.join(base_dir, 'ml_artifacts', 'features.pkl')
    if not os.path.exists(model_path) or not os.path.exists(encoder_path):
        raise FileNotFoundError("Run ml_train.py first to generate model.pkl and label_encoder.pkl")
    _ml_model = joblib.load(model_path)
    _ml_encoder = joblib.load(encoder_path)
    NEIGHBORHOOD_CHOICES = [(c, c) for c in _ml_encoder.classes_]
    if os.path.exists(features_path):
        _ml_features = joblib.load(features_path)
    else:
        _ml_features = {
            'numeric': ['LotArea', 'GrLivArea', 'BedroomAbvGr', 'FullBath', 'HalfBath',
                       'OverallQual', 'YearBuilt', 'TotalBsmtSF', 'GarageCars', 'GarageArea',
                       '1stFlrSF', '2ndFlrSF'],
            'categorical': 'Neighborhood',
            'cat_encoded_col': 'Neighborhood_encoded'
        }


# ---------- Forms ----------

class SignupForm(FlaskForm):
    """Signup form: username, email, password, confirm, profile photo."""
    username = StringField('Username', validators=[DataRequired(), Length(min=2, max=80)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Sign Up')


class LoginForm(FlaskForm):
    """Login form: email and password."""
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember = BooleanField('Remember Me', default=True)
    submit = SubmitField('Log In')


class ForgotPasswordForm(FlaskForm):
    """Forgot password: email input."""
    email = StringField('Email', validators=[DataRequired(), Email()])
    submit = SubmitField('Send Reset Link')


class ResetPasswordForm(FlaskForm):
    """Reset password: new password and confirm."""
    password = PasswordField('New Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Reset Password')


class PredictionForm(FlaskForm):
    """House price prediction form: area, bedrooms, bathrooms, location, etc."""
    LotArea = FloatField('Lot Area (sq ft)', validators=[DataRequired(), NumberRange(min=1, max=1000000)])
    GrLivArea = FloatField('Living Area (sq ft)', validators=[DataRequired(), NumberRange(min=1, max=10000)])
    BedroomAbvGr = IntegerField('Bedrooms', validators=[DataRequired(), NumberRange(min=0, max=20)])
    FullBath = IntegerField('Full Bathrooms', validators=[DataRequired(), NumberRange(min=0, max=10)])
    HalfBath = IntegerField('Half Bathrooms', validators=[DataRequired(), NumberRange(min=0, max=5)])
    OverallQual = IntegerField('Overall Quality (1-10)', validators=[DataRequired(), NumberRange(min=1, max=10)])
    YearBuilt = IntegerField('Year Built', validators=[DataRequired(), NumberRange(min=1800, max=2030)])
    TotalBsmtSF = FloatField('Total Basement Area (sq ft)', validators=[Optional(), NumberRange(min=0, max=10000)])
    GarageCars = IntegerField('Garage Cars', validators=[Optional(), NumberRange(min=0, max=5)])
    GarageArea = FloatField('Garage Area (sq ft)', validators=[Optional(), NumberRange(min=0, max=2000)])
    first_flr_sf = FloatField('1st Floor Area (sq ft)', validators=[Optional(), NumberRange(min=0, max=10000)])
    second_flr_sf = FloatField('2nd Floor Area (sq ft)', validators=[Optional(), NumberRange(min=0, max=10000)])
    Neighborhood = SelectField('Location (Neighborhood)', choices=[], validators=[DataRequired()])
    submit = SubmitField('Predict Price')


class FeedbackForm(FlaskForm):
    """Feedback form for user feedback."""
    feedback = TextAreaField('Your Feedback', validators=[DataRequired(), Length(min=1, max=2000)])
    submit = SubmitField('Submit Feedback')


class ProfileEditForm(FlaskForm):
    """Profile edit: username, email, password (optional), profile photo."""
    username = StringField('Username', validators=[DataRequired(), Length(min=2, max=80)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    current_password = PasswordField('Current Password (leave blank to keep)', validators=[Optional()])
    new_password = PasswordField('New Password (leave blank to keep)', validators=[Optional(), Length(min=6)])
    confirm_password = PasswordField('Confirm New Password', validators=[Optional(), EqualTo('new_password')])
    submit = SubmitField('Save Changes')


# ---------- Login manager ----------

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ---------- Routes ----------

@app.route('/')
def index():
    """Redirect to home if logged in, else to login."""
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    return redirect(url_for('login'))


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """User signup: store hashed password and optional profile photo."""
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    form = SignupForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data).first():
            flash('Email already registered.', 'danger')
            return render_template('signup.html', form=form)
        if User.query.filter_by(username=form.username.data).first():
            flash('Username already taken.', 'danger')
            return render_template('signup.html', form=form)
        hashed = bcrypt.generate_password_hash(form.password.data).decode('utf-8')
        user = User(username=form.username.data, email=form.email.data, password=hashed)
        db.session.add(user)
        db.session.commit()
        flash('Account created. You can log in now.', 'success')
        return redirect(url_for('login'))
    return render_template('signup.html', form=form)


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login with email and password; redirect to home on success."""
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and bcrypt.check_password_hash(user.password, form.password.data):
            login_user(user, remember=form.remember.data)
            next_page = request.args.get('next') or url_for('home')
            return redirect(next_page)
        flash('Invalid email or password.', 'danger')
    return render_template('login.html', form=form)


@app.route('/logout')
@login_required
def logout():
    """Logout and terminate session."""
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    """Forgot password: send reset link (simple token stored in DB)."""
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user:
            token = secrets.token_urlsafe(32)
            expires = datetime.utcnow() + timedelta(seconds=PASSWORD_RESET_EXPIRY)
            prt = PasswordResetToken(user_id=user.id, token=token, expires_at=expires)
            db.session.add(prt)
            db.session.commit()
            reset_url = url_for('reset_password', token=token, _external=True)
            try:
                msg = Message('Password Reset - HomeWorth AI', recipients=[user.email])
                msg.body = f'Click the link to reset your password: {reset_url}\nLink valid for 1 hour.'
                mail.send(msg)
            except Exception:
                pass  # If mail not configured, still show same message for security
            flash('If that email exists, we sent a reset link.', 'info')
        else:
            flash('If that email exists, we sent a reset link.', 'info')
        return redirect(url_for('login'))
    return render_template('forgot_password.html', form=form)


@app.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """Reset password using token from email."""
    if current_user.is_authenticated:
        return redirect(url_for('home'))
    prt = PasswordResetToken.query.filter_by(token=token).first()
    if not prt or prt.expires_at < datetime.utcnow():
        flash('Invalid or expired reset link.', 'danger')
        return redirect(url_for('forgot_password'))
    form = ResetPasswordForm()
    if form.validate_on_submit():
        prt.user.password = bcrypt.generate_password_hash(form.password.data).decode('utf-8')
        db.session.delete(prt)
        db.session.commit()
        flash('Password updated. You can log in now.', 'success')
        return redirect(url_for('login'))
    return render_template('reset_password.html', form=form, token=token)


@app.route('/home', methods=['GET', 'POST'])
@login_required
def home():
    """Home page: prediction form and display predicted price; save history."""
    load_ml_artifacts()
    form = PredictionForm()
    form.Neighborhood.choices = NEIGHBORHOOD_CHOICES
    predicted_price = None
    if form.validate_on_submit():
        # Build feature vector: numeric + encoded neighborhood
        first_flr = form.first_flr_sf.data or 0
        second_flr = form.second_flr_sf.data or 0
        total_bsmt = form.TotalBsmtSF.data or 0
        garage_cars = form.GarageCars.data or 0
        garage_area = form.GarageArea.data or 0
        try:
            neigh_encoded = _ml_encoder.transform([form.Neighborhood.data])[0]
        except Exception:
            neigh_encoded = 0
        # Order must match training: NUMERIC_FEATURES + [Neighborhood_encoded]
        feat_order = _ml_features['numeric'] + [_ml_features['cat_encoded_col']]
        row = {
            'LotArea': form.LotArea.data,
            'GrLivArea': form.GrLivArea.data,
            'BedroomAbvGr': form.BedroomAbvGr.data,
            'FullBath': form.FullBath.data,
            'HalfBath': form.HalfBath.data,
            'OverallQual': form.OverallQual.data,
            'YearBuilt': form.YearBuilt.data,
            'TotalBsmtSF': total_bsmt,
            'GarageCars': garage_cars,
            'GarageArea': garage_area,
            '1stFlrSF': first_flr,
            '2ndFlrSF': second_flr,
            'Neighborhood_encoded': neigh_encoded
        }
        import numpy as np
        X = np.array([[row[k] for k in feat_order]])
        predicted_price_usd = float(_ml_model.predict(X)[0])
        # Convert USD to INR (1 USD = 83 INR)
        predicted_price_inr = predicted_price_usd * 83
        input_data_json = json.dumps({
            'LotArea': form.LotArea.data, 'GrLivArea': form.GrLivArea.data,
            'BedroomAbvGr': form.BedroomAbvGr.data, 'FullBath': form.FullBath.data,
            'HalfBath': form.HalfBath.data, 'OverallQual': form.OverallQual.data,
            'YearBuilt': form.YearBuilt.data, 'TotalBsmtSF': total_bsmt,
            'GarageCars': garage_cars, 'GarageArea': garage_area,
            '1stFlrSF': first_flr, '2ndFlrSF': second_flr, 'Neighborhood': form.Neighborhood.data
        })
        # Store INR price in database
        pred_record = Prediction(user_id=current_user.id, input_data=input_data_json, predicted_price=predicted_price_inr)
        db.session.add(pred_record)
        db.session.commit()
        flash('Prediction saved to history.', 'success')
        # Pass INR price to template
        predicted_price = predicted_price_inr
    return render_template('home.html', form=form, predicted_price=predicted_price)


@app.route('/about')
@login_required
def about():
    """About page: project overview, problem, solution, technologies, AIML explanation."""
    return render_template('about.html')


@app.route('/feedback', methods=['GET', 'POST'])
@login_required
def feedback():
    """Feedback form; store in database with user_id and timestamp."""
    form = FeedbackForm()
    if form.validate_on_submit():
        fb = Feedback(user_id=current_user.id, feedback=form.feedback.data)
        db.session.add(fb)
        db.session.commit()
        flash('Thank you for your feedback!', 'success')
        return redirect(url_for('feedback'))
    return render_template('feedback.html', form=form)


@app.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """Profile page: display user details; form to edit username, email, password, photo."""
    form = ProfileEditForm()
    if request.method == 'GET':
        form.username.data = current_user.username
        form.email.data = current_user.email
    if form.validate_on_submit():
        # Check email/username uniqueness (excluding current user)
        other = User.query.filter(User.email == form.email.data, User.id != current_user.id).first()
        if other:
            flash('Email already in use.', 'danger')
            return render_template('profile.html', form=form)
        other = User.query.filter(User.username == form.username.data, User.id != current_user.id).first()
        if other:
            flash('Username already in use.', 'danger')
            return render_template('profile.html', form=form)
        current_user.username = form.username.data
        current_user.email = form.email.data
        if form.new_password.data:
            if not bcrypt.check_password_hash(current_user.password, form.current_password.data):
                flash('Current password is wrong.', 'danger')
                return render_template('profile.html', form=form)
            current_user.password = bcrypt.generate_password_hash(form.new_password.data).decode('utf-8')
        db.session.commit()
        flash('Profile updated.', 'success')
        return redirect(url_for('profile'))
    return render_template('profile.html', form=form)


@app.route('/history')
@login_required
def prediction_history():
    """Prediction history page: list user's past predictions."""
    page = request.args.get('page', 1, type=int)
    pagination = Prediction.query.filter_by(user_id=current_user.id).order_by(Prediction.timestamp.desc()).paginate(page=page, per_page=10)
    return render_template('history.html', predictions=pagination.items, pagination=pagination)


# ---------- Template filter for history page ----------

@app.template_filter('fromjson')
def fromjson_filter(s):
    """Parse JSON string in template (e.g. prediction input_data)."""
    if not s:
        return {}
    try:
        return json.loads(s)
    except Exception:
        return {}





# ---------- Create tables and run ----------

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True, port=5000)
