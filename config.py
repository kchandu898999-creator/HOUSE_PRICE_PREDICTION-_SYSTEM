# config.py - Application configuration
# Contains secret key, database path, and mail settings

import os
from datetime import timedelta

# Base directory of the project
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Secret key for session and CSRF (change in production)
SECRET_KEY = os.environ.get('SECRET_KEY', 'house-price-prediction-secret-key-2024')

# SQLite database path
SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'house_price.db')
SQLALCHEMY_TRACK_MODIFICATIONS = False

# Max file upload size (2MB) - kept for potential future use
MAX_CONTENT_LENGTH = 2 * 1024 * 1024  # 2MB
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# Flask-Login: remember me cookie duration
REMEMBER_COOKIE_DURATION = timedelta(days=7)

# Flask-Mail (for forgot password - simple implementation)
MAIL_SERVER = os.environ.get('MAIL_SERVER', '')
MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
MAIL_USE_TLS = True
MAIL_USERNAME = os.environ.get('MAIL_USERNAME', '')
MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', '')
MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', 'noreply@houseprice.com')

# Reset token expiry (seconds)
PASSWORD_RESET_EXPIRY = 3600  # 1 hour