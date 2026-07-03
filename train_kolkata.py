"""
============================================================
  AI MODEL TRAINING - KOLKATA AIR QUALITY DATA
  Train models for AQI Prediction and Classification
============================================================
"""

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, accuracy_score, classification_report
import joblib
import os
import json
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# ============================================================
#  CONFIGURATION
# ============================================================

MODEL_DIR = 'ai_models'

# Create models directory if it doesn't exist
if not os.path.exists(MODEL_DIR):
    os.makedirs(MODEL_DIR)

# ============================================================
#  LOAD DATA
# ============================================================

def load_kolkata_data():
    """Load Kolkata air quality data from CSV"""
    
    # Try different possible filenames
    possible_files = [
        'air_quality_historical.csv',
        'kolkata_air_quality.csv',
        'kolkata_data.csv',
        'air_quality_kolkata.csv'
    ]
    
    df = None
    for filename in possible_files:
        try:
            df = pd.read_csv(filename)
            print(f"✅ Loaded data from: {filename}")
            break
        except FileNotFoundError:
            continue
    
    if df is None:
        print("❌ No data file found!")
        print("📌 Please place your CSV file in the project directory.")
        print("   Expected filename: air_quality_historical.csv")
        return None
    
    print(f"📊 Total records: {len(df)}")
    print(f"📋 Columns: {df.columns.tolist()}")
    
    return df

# ============================================================
#  CLEAN AND PREPARE DATA
# ============================================================

def clean_data(df):
    """Clean the data and handle missing values"""
    
    # Remove rows where all pollutant columns are empty
    pollutant_cols = ['pm10', 'pm2_5', 'carbon_monoxide', 'nitrogen_dioxide', 
                     'sulphur_dioxide', 'ozone']
    
    # Replace empty strings with NaN
    df = df.replace('', np.nan)
    df = df.replace(',,,', np.nan)
    
    # Convert date column
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'], format='%d-%m-%Y', errors='coerce')
    
    # Convert numeric columns
    for col in pollutant_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Drop rows where all pollutants are NaN
    df = df.dropna(subset=pollutant_cols, how='all')
    
    # Forward fill missing values (temporal)
    df = df.sort_values('date')
    for col in pollutant_cols:
        if col in df.columns:
            df[col] = df[col].fillna(method='ffill').fillna(method='bfill')
    
    print(f"🧹 Cleaned data: {len(df)} records remaining")
    return df

# ============================================================
#  CREATE US AQI (Standard AQI)
# ============================================================

def calculate_us_aqi(row):
    """
    Calculate US EPA AQI from individual pollutants
    """
    # PM2.5 breakpoints (US EPA)
    pm25 = row.get('pm2_5', 0)
    pm10 = row.get('pm10', 0)
    co = row.get('carbon_monoxide', 0) / 1000  # Convert to ppm
    no2 = row.get('nitrogen_dioxide', 0)
    so2 = row.get('sulphur_dioxide', 0)
    o3 = row.get('ozone', 0)
    
    aqi_values = []
    
    # PM2.5
    if pd.notna(pm25) and pm25 > 0:
        if pm25 <= 12.0:
            aqi = (50 / 12.0) * pm25
        elif pm25 <= 35.4:
            aqi = ((100 - 51) / (35.4 - 12.1)) * (pm25 - 12.1) + 51
        elif pm25 <= 55.4:
            aqi = ((150 - 101) / (55.4 - 35.5)) * (pm25 - 35.5) + 101
        elif pm25 <= 150.4:
            aqi = ((200 - 151) / (150.4 - 55.5)) * (pm25 - 55.5) + 151
        elif pm25 <= 250.4:
            aqi = ((300 - 201) / (250.4 - 150.5)) * (pm25 - 150.5) + 201
        else:
            aqi = ((500 - 301) / (500.4 - 250.5)) * (pm25 - 250.5) + 301
        aqi_values.append(aqi)
    
    # PM10
    if pd.notna(pm10) and pm10 > 0:
        if pm10 <= 54:
            aqi = (50 / 54) * pm10
        elif pm10 <= 154:
            aqi = ((100 - 51) / (154 - 55)) * (pm10 - 55) + 51
        elif pm10 <= 254:
            aqi = ((150 - 101) / (254 - 155)) * (pm10 - 155) + 101
        elif pm10 <= 354:
            aqi = ((200 - 151) / (354 - 255)) * (pm10 - 255) + 151
        elif pm10 <= 424:
            aqi = ((300 - 201) / (424 - 355)) * (pm10 - 355) + 201
        else:
            aqi = ((500 - 301) / (604 - 425)) * (pm10 - 425) + 301
        aqi_values.append(aqi)
    
    # CO (ppm)
    if pd.notna(co) and co > 0:
        if co <= 4.4:
            aqi = (50 / 4.4) * co
        elif co <= 9.4:
            aqi = ((100 - 51) / (9.4 - 4.5)) * (co - 4.5) + 51
        elif co <= 12.4:
            aqi = ((150 - 101) / (12.4 - 9.5)) * (co - 9.5) + 101
        elif co <= 15.4:
            aqi = ((200 - 151) / (15.4 - 12.5)) * (co - 12.5) + 151
        elif co <= 30.4:
            aqi = ((300 - 201) / (30.4 - 15.5)) * (co - 15.5) + 201
        else:
            aqi = ((500 - 301) / (50.4 - 30.5)) * (co - 30.5) + 301
        aqi_values.append(aqi)
    
    # Return max AQI
    if aqi_values:
        return max(aqi_values)
    return 0

# ============================================================
#  CREATE FEATURES
# ============================================================

def create_features(df):
    """Create additional features for modeling"""
    
    # Calculate US AQI if not present
    if 'us_aqi' not in df.columns or df['us_aqi'].isna().all():
        print("📊 Calculating US AQI from pollutants...")
        df['us_aqi'] = df.apply(calculate_us_aqi, axis=1)
    
    # Use European AQI if available
    if 'european_aqi' in df.columns:
        df['aqi'] = df['european_aqi'].fillna(df['us_aqi'])
    else:
        df['aqi'] = df['us_aqi']
    
    # Create AQI categories
    def get_category(aqi):
        if aqi <= 50: return 'Good'
        elif aqi <= 100: return 'Moderate'
        elif aqi <= 150: return 'Unhealthy for Sensitive'
        elif aqi <= 200: return 'Unhealthy'
        elif aqi <= 300: return 'Very Unhealthy'
        else: return 'Hazardous'
    
    df['aqi_category'] = df['aqi'].apply(get_category)
    
    # Time-based features
    if 'date' in df.columns:
        df['timestamp'] = pd.to_datetime(df['date'])
        df['day_of_year'] = df['timestamp'].dt.dayofyear
        df['month'] = df['timestamp'].dt.month
        df['day'] = df['timestamp'].dt.day
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
    
    # Lag features
    df = df.sort_values('date')
    df['aqi_lag_1'] = df['aqi'].shift(1)
    df['aqi_lag_2'] = df['aqi'].shift(2)
    df['aqi_lag_3'] = df['aqi'].shift(3)
    df['aqi_rolling_7'] = df['aqi'].rolling(7, min_periods=1).mean()
    df['aqi_rolling_30'] = df['aqi'].rolling(30, min_periods=1).mean()
    
    # Drop rows with NaN
    df = df.dropna()
    
    print(f"✅ Features created. {len(df)} records remaining")
    return df

# ============================================================
#  PREPARE DATA FOR MODELING
# ============================================================

def prepare_data(df):
    """Prepare features and targets for modeling"""
    
    # Feature columns
    feature_columns = [
        'pm10', 'pm2_5', 'carbon_monoxide', 'nitrogen_dioxide',
        'sulphur_dioxide', 'ozone', 'dust', 'uv_index',
        'aerosol_optical_depth'
    ]
    
    # Add time features if they exist
    time_features = ['month', 'day', 'day_of_week', 'is_weekend', 'day_of_year']
    for feat in time_features:
        if feat in df.columns:
            feature_columns.append(feat)
    
    # Add lag features
    lag_features = ['aqi_lag_1', 'aqi_lag_2', 'aqi_lag_3', 'aqi_rolling_7', 'aqi_rolling_30']
    for feat in lag_features:
        if feat in df.columns:
            feature_columns.append(feat)
    
    # Ensure all features exist
    available_features = [col for col in feature_columns if col in df.columns]
    
    X = df[available_features].values
    y_reg = df['aqi'].values
    
    # Classification target
    label_encoder = LabelEncoder()
    y_cls = label_encoder.fit_transform(df['aqi_category'].values)
    
    print(f"✅ Using {len(available_features)} features")
    print(f"✅ Features: {available_features}")
    print(f"✅ Classes: {label_encoder.classes_.tolist()}")
    
    return X, y_reg, y_cls, label_encoder, available_features

# ============================================================
#  TRAIN MODELS
# ============================================================

def train_models(X, y_reg, y_cls):
    """Train all models"""
    
    # Split data
    X_train, X_test, y_train_reg, y_test_reg = train_test_split(
        X, y_reg, test_size=0.2, random_state=42
    )
    
    _, _, y_train_cls, y_test_cls = train_test_split(
        X, y_cls, test_size=0.2, random_state=42
    )
    
    # Scale features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    print("\n" + "="*60)
    print("📊 TRAINING MODELS")
    print("="*60)
    print(f"Training samples: {len(X_train)}")
    print(f"Test samples: {len(X_test)}")
    print("="*60 + "\n")
    
    models = {}
    
    # 1. Linear Regression
    print("🔄 Training Linear Regression...")
    lr = LinearRegression()
    lr.fit(X_train_scaled, y_train_reg)
    models['linear_regression'] = lr
    
    # 2. Random Forest Regressor
    print("🔄 Training Random Forest Regressor...")
    rf_reg = RandomForestRegressor(
        n_estimators=100,
        max_depth=15,
        min_samples_split=5,
        random_state=42,
        n_jobs=-1
    )
    rf_reg.fit(X_train_scaled, y_train_reg)
    models['random_forest_regressor'] = rf_reg
    
    # 3. Random Forest Classifier
    print("🔄 Training Random Forest Classifier...")
    rf_cls = RandomForestClassifier(
        n_estimators=100,
        max_depth=15,
        min_samples_split=5,
        random_state=42,
        n_jobs=-1
    )
    rf_cls.fit(X_train_scaled, y_train_cls)
    models['random_forest_classifier'] = rf_cls
    
    # Evaluate models
    print("\n" + "="*60)
    print("📊 MODEL EVALUATION")
    print("="*60)
    
    # Regression evaluation
    for name, model in [('Linear Regression', lr), ('Random Forest', rf_reg)]:
        y_pred = model.predict(X_test_scaled)
        mae = mean_absolute_error(y_test_reg, y_pred)
        mse = mean_squared_error(y_test_reg, y_pred)
        rmse = np.sqrt(mse)
        r2 = r2_score(y_test_reg, y_pred)
        
        print(f"\n{name}:")
        print(f"  MAE:  {mae:.2f}")
        print(f"  RMSE: {rmse:.2f}")
        print(f"  R²:   {r2:.3f}")
    
    # Classification evaluation
    y_pred_cls = rf_cls.predict(X_test_scaled)
    accuracy = accuracy_score(y_test_cls, y_pred_cls)
    print(f"\nRandom Forest Classifier:")
    print(f"  Accuracy: {accuracy:.3f}")
    
    # Cross-validation scores
    cv_scores = cross_val_score(rf_reg, X_train_scaled, y_train_reg, cv=5)
    print(f"\nRF Regressor CV Score (5-fold): {cv_scores.mean():.3f} (+/- {cv_scores.std():.3f})")
    
    return models, scaler, X_test_scaled, y_test_reg, y_test_cls

# ============================================================
#  SAVE MODELS
# ============================================================

def save_models(models, scaler, label_encoder, feature_names):
    """Save trained models and metadata"""
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Save each model
    for name, model in models.items():
        model_path = os.path.join(MODEL_DIR, f'{name}_{timestamp}.pkl')
        joblib.dump(model, model_path)
        print(f"✅ Saved {name} to {model_path}")
    
    # Save scaler
    scaler_path = os.path.join(MODEL_DIR, f'scaler_{timestamp}.pkl')
    joblib.dump(scaler, scaler_path)
    print(f"✅ Saved scaler to {scaler_path}")
    
    # Save label encoder
    encoder_path = os.path.join(MODEL_DIR, f'label_encoder_{timestamp}.pkl')
    joblib.dump(label_encoder, encoder_path)
    print(f"✅ Saved label encoder to {encoder_path}")
    
    # Save metadata
    metadata = {
        'timestamp': timestamp,
        'feature_names': feature_names,
        'model_names': list(models.keys()),
        'model_files': {name: f'{name}_{timestamp}.pkl' for name in models.keys()},
        'scaler_file': f'scaler_{timestamp}.pkl',
        'encoder_file': f'label_encoder_{timestamp}.pkl',
        'classes': label_encoder.classes_.tolist() if hasattr(label_encoder, 'classes_') else []
    }
    
    metadata_path = os.path.join(MODEL_DIR, f'metadata_{timestamp}.json')
    with open(metadata_path, 'w') as f:
        json.dump(metadata, f, indent=2)
    print(f"✅ Saved metadata to {metadata_path}")
    
    # Save latest metadata (overwrite)
    latest_path = os.path.join(MODEL_DIR, 'latest_metadata.json')
    with open(latest_path, 'w') as f:
        json.dump(metadata, f, indent=2)
    print(f"✅ Updated latest metadata at {latest_path}")

# ============================================================
#  MAIN EXECUTION
# ============================================================

def main():
    print("\n" + "="*60)
    print("🤖 AI MODEL TRAINING - KOLKATA AIR QUALITY")
    print("="*60 + "\n")
    
    # Load data
    print("📊 Loading Kolkata data...")
    df = load_kolkata_data()
    
    if df is None:
        return
    
    # Clean data
    print("\n🧹 Cleaning data...")
    df = clean_data(df)
    
    # Create features
    print("\n🔧 Creating features...")
    df = create_features(df)
    
    if len(df) < 50:
        print("❌ Not enough data for training. Need at least 50 records.")
        print(f"   Current records: {len(df)}")
        return
    
    # Prepare data
    print("\n📊 Preparing data for modeling...")
    X, y_reg, y_cls, label_encoder, feature_names = prepare_data(df)
    
    # Train models
    models, scaler, X_test, y_test_reg, y_test_cls = train_models(X, y_reg, y_cls)
    
    # Save models
    print("\n💾 Saving models...")
    save_models(models, scaler, label_encoder, feature_names)
    
    # Show feature importance
    if 'random_forest_regressor' in models:
        print("\n📊 Feature Importance (Random Forest):")
        rf = models['random_forest_regressor']
        importances = rf.feature_importances_
        sorted_idx = np.argsort(importances)[::-1]
        for idx in sorted_idx[:10]:
            print(f"   {feature_names[idx]}: {importances[idx]:.4f}")
    
    print("\n" + "="*60)
    print("✅ TRAINING COMPLETE!")
    print("="*60)
    print(f"\n📁 Models saved to: {MODEL_DIR}/")
    print("🤖 Models ready for prediction!")
    print("\n🧪 Test prediction with:")
    print(f"   curl -X POST http://172.19.105.242:5000/api/predict -H 'Content-Type: application/json' -d '{{\"temperature\":30,\"humidity\":65,\"pm25\":45,\"pm10\":80,\"co\":2.5,\"no2\":15,\"so2\":10,\"o3\":20}}'")
    
    # Print data statistics
    print(f"\n📊 Training Data Statistics:")
    print(f"   Total Records: {len(df)}")
    print(f"   Features Used: {len(feature_names)}")
    print(f"   AQI Range: {y_reg.min():.0f} - {y_reg.max():.0f}")
    print(f"   Average AQI: {y_reg.mean():.1f}")

if __name__ == "__main__":
    main()