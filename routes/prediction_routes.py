"""
============================================================
  PREDICTION ROUTES - AI Model Endpoints
  Handles AQI predictions using trained models
============================================================
"""

import joblib
import json
import os
import numpy as np
from flask import Blueprint, request, jsonify
from models.database import db, Reading, Prediction
from datetime import datetime

pred_bp = Blueprint('prediction', __name__, url_prefix='/api')

# Model directory
MODEL_DIR = 'ai_models'

# Cache for loaded models
_model_cache = {}

# ============================================================
#  LOAD MODELS
# ============================================================

def load_models():
    """Load the latest trained models"""
    global _model_cache
    
    if _model_cache:
        return _model_cache
    
    try:
        # Load latest metadata
        metadata_path = os.path.join(MODEL_DIR, 'latest_metadata.json')
        if not os.path.exists(metadata_path):
            print("⚠️ No trained models found. Please run train_models.py first.")
            return None
        
        with open(metadata_path, 'r') as f:
            metadata = json.load(f)
        
        # Load models
        models = {}
        for name, file in metadata['model_files'].items():
            model_path = os.path.join(MODEL_DIR, file)
            if os.path.exists(model_path):
                models[name] = joblib.load(model_path)
                print(f"✅ Loaded {name}")
            else:
                print(f"⚠️ Model file not found: {model_path}")
        
        # Load scaler
        scaler_path = os.path.join(MODEL_DIR, metadata['scaler_file'])
        if os.path.exists(scaler_path):
            scaler = joblib.load(scaler_path)
            print("✅ Loaded scaler")
        else:
            print("⚠️ Scaler file not found")
            return None
        
        # Load label encoder
        encoder_path = os.path.join(MODEL_DIR, metadata['encoder_file'])
        if os.path.exists(encoder_path):
            label_encoder = joblib.load(encoder_path)
            print("✅ Loaded label encoder")
        else:
            print("⚠️ Label encoder file not found")
            return None
        
        _model_cache = {
            'models': models,
            'scaler': scaler,
            'label_encoder': label_encoder,
            'feature_names': metadata['feature_names'],
            'metadata': metadata
        }
        
        print(f"✅ Loaded {len(models)} models successfully!")
        return _model_cache
        
    except Exception as e:
        print(f"❌ Error loading models: {e}")
        return None

# ============================================================
#  PREDICTION ENDPOINTS
# ============================================================

@pred_bp.route('/predict', methods=['POST'])
def predict():
    """
    Make AQI prediction from sensor data
    Expected JSON:
    {
        "temperature": 30.5,
        "humidity": 65.0,
        "pm25": 45.0,
        "pm10": 80.0,
        "co": 2.5,
        "no2": 15.0,
        "so2": 10.0,
        "o3": 20.0,
        "reading_id": 123  (optional)
    }
    """
    try:
        # Load models
        cache = load_models()
        if not cache:
            return jsonify({
                'status': 'error',
                'message': 'No trained models found. Please train models first using: python train_models.py'
            }), 404
        
        data = request.get_json()
        if not data:
            return jsonify({
                'status': 'error',
                'message': 'No JSON data provided'
            }), 400
        
        # Extract features
        features = {
            'temperature': data.get('temperature', 25.0),
            'humidity': data.get('humidity', 50.0),
            'pm25': data.get('pm25', 0),
            'pm10': data.get('pm10', 0),
            'co': data.get('co', 0),
            'no2': data.get('no2', 0),
            'so2': data.get('so2', 0),
            'o3': data.get('o3', 0)
        }
        
        # Add time features
        now = datetime.now()
        features['hour'] = now.hour
        features['day_of_week'] = now.weekday()
        features['month'] = now.month
        features['is_weekend'] = 1 if now.weekday() >= 5 else 0
        
        # Add lag features (using current values as approximation)
        avg_aqi = (features['pm25'] * 0.5 + features['pm10'] * 0.3 + features['co'] * 10)
        features['aqi_lag_1'] = avg_aqi * 0.9
        features['aqi_lag_2'] = avg_aqi * 0.8
        features['aqi_lag_3'] = avg_aqi * 0.7
        features['aqi_rolling_3'] = avg_aqi * 0.85
        features['aqi_rolling_6'] = avg_aqi * 0.8
        
        # Create feature vector in correct order
        feature_names = cache['feature_names']
        feature_vector = np.array([features.get(name, 0) for name in feature_names]).reshape(1, -1)
        
        # Scale features
        scaled_features = cache['scaler'].transform(feature_vector)
        
        # Make predictions
        predictions = {}
        
        for name, model in cache['models'].items():
            try:
                if 'classifier' in name:
                    # Classification
                    pred_class = model.predict(scaled_features)[0]
                    class_name = cache['label_encoder'].inverse_transform([pred_class])[0]
                    
                    # Get probabilities
                    try:
                        probs = model.predict_proba(scaled_features)[0]
                        confidence = float(max(probs))
                    except:
                        confidence = 0.7
                    
                    predictions[name] = {
                        'type': 'classification',
                        'category': class_name,
                        'confidence': confidence
                    }
                else:
                    # Regression
                    pred_value = float(model.predict(scaled_features)[0])
                    pred_value = max(0, min(500, pred_value))  # Clamp to valid range
                    
                    # Get category from predicted value
                    if pred_value <= 50:
                        category = 'Good'
                    elif pred_value <= 100:
                        category = 'Moderate'
                    elif pred_value <= 150:
                        category = 'Unhealthy for Sensitive'
                    elif pred_value <= 200:
                        category = 'Unhealthy'
                    elif pred_value <= 300:
                        category = 'Very Unhealthy'
                    else:
                        category = 'Hazardous'
                    
                    predictions[name] = {
                        'type': 'regression',
                        'predicted_aqi': pred_value,
                        'category': category,
                        'confidence': 0.85
                    }
            except Exception as e:
                print(f"⚠️ Error in model {name}: {e}")
                predictions[name] = {
                    'type': 'error',
                    'message': str(e)
                }
        
        # Store prediction if reading_id provided
        reading_id = data.get('reading_id')
        if reading_id:
            try:
                for name, pred_data in predictions.items():
                    if pred_data.get('type') != 'error':
                        prediction = Prediction(
                            reading_id=reading_id,
                            predicted_aqi=pred_data.get('predicted_aqi', 0),
                            predicted_class=pred_data.get('category', 'Unknown'),
                            model_type=name,
                            confidence_score=pred_data.get('confidence', 0.7)
                        )
                        db.session.add(prediction)
                db.session.commit()
                print(f"✅ Stored predictions for reading_id: {reading_id}")
            except Exception as e:
                print(f"⚠️ Could not store predictions: {e}")
                db.session.rollback()
        
        return jsonify({
            'status': 'success',
            'timestamp': datetime.now().isoformat(),
            'input_features': features,
            'predictions': predictions
        }), 200
        
    except Exception as e:
        print(f"❌ Prediction error: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@pred_bp.route('/predictions/history', methods=['GET'])
def get_prediction_history():
    """Get historical predictions"""
    try:
        limit = request.args.get('limit', 50, type=int)
        model_type = request.args.get('model')
        
        query = Prediction.query
        
        if model_type:
            query = query.filter(Prediction.model_type == model_type)
        
        predictions = query.order_by(
            Prediction.prediction_time.desc()
        ).limit(limit).all()
        
        result = [{
            'pred_id': p.pred_id,
            'reading_id': p.reading_id,
            'predicted_aqi': p.predicted_aqi,
            'predicted_class': p.predicted_class,
            'model_type': p.model_type,
            'confidence': p.confidence_score,
            'prediction_time': p.prediction_time.strftime('%Y-%m-%d %H:%M:%S')
        } for p in predictions]
        
        return jsonify({
            'status': 'success',
            'count': len(result),
            'data': result
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@pred_bp.route('/predictions/compare', methods=['GET'])
def compare_predictions():
    """Compare model predictions with actual AQI"""
    try:
        limit = request.args.get('limit', 20, type=int)
        
        # Get readings with predictions
        readings = Reading.query.join(
            Prediction, Reading.reading_id == Prediction.reading_id
        ).filter(
            Reading.aqi_value.isnot(None)
        ).order_by(
            Reading.timestamp.desc()
        ).limit(limit).all()
        
        result = []
        for reading in readings:
            preds = Prediction.query.filter_by(
                reading_id=reading.reading_id
            ).all()
            
            pred_data = {}
            for pred in preds:
                pred_data[pred.model_type] = {
                    'predicted_aqi': pred.predicted_aqi,
                    'category': pred.predicted_class,
                    'confidence': pred.confidence_score
                }
            
            result.append({
                'reading_id': reading.reading_id,
                'timestamp': reading.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                'actual_aqi': reading.aqi_value,
                'actual_category': reading.aqi_category,
                'predictions': pred_data
            })
        
        return jsonify({
            'status': 'success',
            'count': len(result),
            'data': result
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@pred_bp.route('/model_info', methods=['GET'])
def get_model_info():
    """Get information about loaded models"""
    try:
        cache = load_models()
        if not cache:
            return jsonify({
                'status': 'error',
                'message': 'No models loaded. Please train models first: python train_models.py'
            }), 404
        
        info = {
            'status': 'success',
            'models': list(cache['models'].keys()),
            'features': cache['feature_names'],
            'feature_count': len(cache['feature_names']),
            'timestamp': cache['metadata'].get('timestamp'),
            'model_files': cache['metadata'].get('model_files', {})
        }
        
        return jsonify(info), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@pred_bp.route('/predict/batch', methods=['POST'])
def predict_batch():
    """
    Make predictions for multiple readings
    Expected JSON:
    {
        "readings": [
            {"temperature": 30, "pm25": 45, ...},
            {"temperature": 32, "pm25": 50, ...}
        ]
    }
    """
    try:
        cache = load_models()
        if not cache:
            return jsonify({
                'status': 'error',
                'message': 'No trained models found'
            }), 404
        
        data = request.get_json()
        readings = data.get('readings', [])
        
        if not readings:
            return jsonify({
                'status': 'error',
                'message': 'No readings provided'
            }), 400
        
        results = []
        for reading in readings:
            # Make prediction for each reading
            features = {
                'temperature': reading.get('temperature', 25.0),
                'humidity': reading.get('humidity', 50.0),
                'pm25': reading.get('pm25', 0),
                'pm10': reading.get('pm10', 0),
                'co': reading.get('co', 0),
                'no2': reading.get('no2', 0),
                'so2': reading.get('so2', 0),
                'o3': reading.get('o3', 0)
            }
            
            # Add time features (using current time)
            now = datetime.now()
            features['hour'] = now.hour
            features['day_of_week'] = now.weekday()
            features['month'] = now.month
            features['is_weekend'] = 1 if now.weekday() >= 5 else 0
            
            # Add lag features
            avg_aqi = (features['pm25'] * 0.5 + features['pm10'] * 0.3 + features['co'] * 10)
            features['aqi_lag_1'] = avg_aqi * 0.9
            features['aqi_lag_2'] = avg_aqi * 0.8
            features['aqi_lag_3'] = avg_aqi * 0.7
            features['aqi_rolling_3'] = avg_aqi * 0.85
            features['aqi_rolling_6'] = avg_aqi * 0.8
            
            # Create feature vector
            feature_names = cache['feature_names']
            feature_vector = np.array([features.get(name, 0) for name in feature_names]).reshape(1, -1)
            
            # Scale features
            scaled_features = cache['scaler'].transform(feature_vector)
            
            # Get predictions from regressors
            reg_models = [name for name in cache['models'].keys() if 'classifier' not in name]
            predictions = {}
            
            for name in reg_models:
                try:
                    pred_value = float(cache['models'][name].predict(scaled_features)[0])
                    pred_value = max(0, min(500, pred_value))
                    
                    # Get category
                    if pred_value <= 50:
                        category = 'Good'
                    elif pred_value <= 100:
                        category = 'Moderate'
                    elif pred_value <= 150:
                        category = 'Unhealthy for Sensitive'
                    elif pred_value <= 200:
                        category = 'Unhealthy'
                    elif pred_value <= 300:
                        category = 'Very Unhealthy'
                    else:
                        category = 'Hazardous'
                    
                    predictions[name] = {
                        'predicted_aqi': pred_value,
                        'category': category
                    }
                except Exception as e:
                    predictions[name] = {'error': str(e)}
            
            results.append({
                'input': features,
                'predictions': predictions
            })
        
        return jsonify({
            'status': 'success',
            'count': len(results),
            'results': results
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

# ============================================================
#  HELPER FUNCTIONS
# ============================================================

def get_aqi_category(aqi):
    """Get AQI category from value"""
    if aqi <= 50:
        return 'Good'
    elif aqi <= 100:
        return 'Moderate'
    elif aqi <= 150:
        return 'Unhealthy for Sensitive'
    elif aqi <= 200:
        return 'Unhealthy'
    elif aqi <= 300:
        return 'Very Unhealthy'
    else:
        return 'Hazardous'