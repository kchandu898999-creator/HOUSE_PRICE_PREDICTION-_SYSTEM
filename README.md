# House Price Prediction using AI/ML

A complete web application for predicting house prices using a trained Random Forest model. Includes user authentication, profile management, feedback, and prediction history.

## Tech Stack

- **Backend:** Python, Flask, Flask-Login, Flask-WTF, Flask-Bcrypt, Flask-SQLAlchemy, Flask-Mail, SQLite
- **Data & ML:** Pandas, NumPy, Scikit-learn, Joblib
- **Frontend:** HTML, CSS, JavaScript, Bootstrap 5

## Project Structure

```
House Price Prediction/
├── app.py                 # Main Flask application
├── config.py              # Configuration (secret key, DB, uploads, mail)
├── models.py              # Database models (User, Feedback, Prediction)
├── ml_train.py            # ML training script (run once to generate model)
├── requirements.txt      # Python dependencies
├── train.csv              # Dataset (Ames Housing)
├── ml_artifacts/          # Trained model and encoder (created by ml_train.py)
│   ├── model.pkl
│   ├── label_encoder.pkl
│   └── features.pkl
├── instance/              # SQLite database (created on first run)
├── static/
│   ├── css/style.css
│   └── uploads/profiles/  # User profile photos
├── templates/             # HTML templates
│   ├── base.html
│   ├── login.html
│   ├── signup.html
│   ├── forgot_password.html
│   ├── reset_password.html
│   ├── home.html
│   ├── about.html
│   ├── feedback.html
│   ├── profile.html
│   └── history.html
└── README.md
```

## Setup Steps

1. **Create a virtual environment (recommended):**
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Train the ML model (if not already done):**
   ```bash
   python ml_train.py
   ```
   This reads `train.csv`, trains a Random Forest regressor, and saves `model.pkl` and `label_encoder.pkl` in `ml_artifacts/`.

4. **Run the Flask application:**
   ```bash
   python app.py
   ```
   The app will run at `http://127.0.0.1:5000`.

## How to Run the Project

1. Open a browser and go to: **http://127.0.0.1:5000**
2. Click **Sign Up** to create an account (username, email, password, optional profile photo).
3. After signup, click **Login** and enter your email and password.
4. After login you will be on the **Home** page. Use the prediction form to enter property details (area, bedrooms, bathrooms, location, etc.) and click **Predict Price** to see the estimated price.
5. Use the navigation bar to open **About**, **Feedback**, **Profile**, and **History** (prediction history).

## Login Credentials Example

After signup, use the same email and password you registered with. Example (you must sign up first):

- **Email:** your_email@example.com  
- **Password:** (the password you set during signup)

There is no pre-created admin account; every user signs up and then logs in.

## Features

- **Signup:** Username, email, password, confirm password, optional profile photo. Passwords are stored hashed (Bcrypt).
- **Login:** Email + password. Invalid credentials show an error; valid login redirects to Home.
- **Forgot Password:** Enter email; a reset link is generated (stored in DB). If Flask-Mail is configured, the link is emailed; otherwise you can implement sending separately.
- **Logout:** Session is terminated.
- **Home:** Prediction form (area, bedrooms, bathrooms, location, etc.). Predicted price is displayed and saved to history.
- **About:** Project overview, problem statement, solution, technologies, AI/ML explanation.
- **Feedback:** Feedback form; stored with user ID and timestamp.
- **Profile:** View and edit username, email, password, profile photo.
- **History:** List of past predictions with price and timestamp.

## Database

- **SQLite** database is created automatically in `instance/house_price.db` on first run.
- Tables: `users`, `feedback`, `predictions`, `password_reset_tokens`.

## Forgot Password / Mail

To send real reset emails, set environment variables (or edit `config.py`):

- `MAIL_USERNAME` – e.g. your Gmail address  
- `MAIL_PASSWORD` – app password (not your normal password)  
- `MAIL_DEFAULT_SENDER` – sender email  

If mail is not configured, the reset token is still created and stored; you can implement a simple “show token on screen for testing” or use a mail service later.

## Notes

- The dataset (`train.csv`) is the Ames Housing dataset. Ensure it is in the project folder before running `ml_train.py`.
- Profile photos are stored under `static/uploads/profiles/` (max 2MB; PNG, JPG, GIF allowed).
- All forms use CSRF protection (Flask-WTF).
