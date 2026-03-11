# ml_train.py - Machine Learning training script for House Price Prediction
# Loads train.csv, preprocesses data, trains Random Forest, saves model with joblib

import os
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import joblib

# Project base directory
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATA_PATH = os.path.join(BASE_DIR, 'train.csv')
MODEL_DIR = os.path.join(BASE_DIR, 'ml_artifacts')

# Features used for prediction (must match form in app)
# Numeric features from dataset
NUMERIC_FEATURES = [
    'LotArea', 'GrLivArea', 'BedroomAbvGr', 'FullBath', 'HalfBath',
    'OverallQual', 'YearBuilt', 'TotalBsmtSF', 'GarageCars', 'GarageArea',
    '1stFlrSF', '2ndFlrSF'
]
# Categorical feature (location)
CAT_FEATURE = 'Neighborhood'
TARGET = 'SalePrice'


def load_and_preprocess():
    """Load train.csv and preprocess: handle missing values, encode categorical."""
    df = pd.read_csv(DATA_PATH)

    # Select required columns (drop rows with missing target)
    features = NUMERIC_FEATURES + [CAT_FEATURE, TARGET]
    # Ensure all columns exist
    for col in features:
        if col not in df.columns:
            raise ValueError(f"Column '{col}' not found in dataset.")
    df = df[features].copy()

    # Drop rows where target is missing
    df = df.dropna(subset=[TARGET])

    # Fill missing numeric values with median
    for col in NUMERIC_FEATURES:
        if df[col].isna().any():
            df[col] = df[col].fillna(df[col].median())

    # Fill missing categorical with mode
    if df[CAT_FEATURE].isna().any():
        df[CAT_FEATURE] = df[CAT_FEATURE].fillna(df[CAT_FEATURE].mode().iloc[0])

    # Label encode Neighborhood so model gets numeric input
    le = LabelEncoder()
    df[CAT_FEATURE + '_encoded'] = le.fit_transform(df[CAT_FEATURE].astype(str))

    X = df[NUMERIC_FEATURES + [CAT_FEATURE + '_encoded']]
    y = df[TARGET]

    return X, y, le


def train_and_save():
    """Train Random Forest, evaluate, save model and label encoder."""
    os.makedirs(MODEL_DIR, exist_ok=True)

    print("Loading and preprocessing data...")
    X, y, label_encoder = load_and_preprocess()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    print("Training Random Forest Regressor...")
    model = RandomForestRegressor(n_estimators=100, random_state=42, max_depth=15)
    model.fit(X_train, y_train)

    # Evaluate
    y_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    r2 = r2_score(y_test, y_pred)
    print(f"MAE: {mae:.2f}, RMSE: {rmse:.2f}, R2: {r2:.4f}")

    # Save model, label encoder, and feature list for use in Flask app
    model_path = os.path.join(MODEL_DIR, 'model.pkl')
    encoder_path = os.path.join(MODEL_DIR, 'label_encoder.pkl')
    features_path = os.path.join(MODEL_DIR, 'features.pkl')
    joblib.dump(model, model_path)
    joblib.dump(label_encoder, encoder_path)
    joblib.dump({
        'numeric': NUMERIC_FEATURES,
        'categorical': CAT_FEATURE,
        'cat_encoded_col': CAT_FEATURE + '_encoded'
    }, features_path)
    print("Model saved to ml_artifacts/model.pkl")
    print("Label encoder saved to ml_artifacts/label_encoder.pkl")
    return model, label_encoder


if __name__ == '__main__':
    train_and_save()
