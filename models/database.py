from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Location(db.Model):
    """Location table storing city and region information"""
    __tablename__ = 'locations'
    
    location_id = db.Column(db.Integer, primary_key=True)
    city = db.Column(db.String(100), nullable=False)
    state = db.Column(db.String(100))
    country = db.Column(db.String(100), default='India')
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    population = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship with readings
    readings = db.relationship('Reading', backref='location', lazy=True)
    
    def to_dict(self):
        return {
            'location_id': self.location_id,
            'city': self.city,
            'state': self.state,
            'country': self.country,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'population': self.population
        }

class Reading(db.Model):
    """Reading table storing all sensor data"""
    __tablename__ = 'readings'
    
    reading_id = db.Column(db.Integer, primary_key=True)
    location_id = db.Column(db.Integer, db.ForeignKey('locations.location_id'), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Sensor data from ESP32
    temperature = db.Column(db.Float)
    humidity = db.Column(db.Float)
    pm25 = db.Column(db.Float)
    pm10 = db.Column(db.Float)
    co = db.Column(db.Float)
    no2 = db.Column(db.Float)
    so2 = db.Column(db.Float)
    o3 = db.Column(db.Float)
    
    # Calculated fields
    aqi_value = db.Column(db.Integer)
    aqi_category = db.Column(db.String(50))
    is_alert = db.Column(db.Boolean, default=False)
    
    # Relationships
    predictions = db.relationship('Prediction', backref='reading', lazy=True)
    
    def to_dict(self):
        location_name = self.location.city if self.location else 'Unknown'
        return {
            'reading_id': self.reading_id,
            'location_id': self.location_id,
            'location': location_name,
            'timestamp': self.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'temperature': self.temperature,
            'humidity': self.humidity,
            'pm25': self.pm25,
            'pm10': self.pm10,
            'co': self.co,
            'no2': self.no2,
            'so2': self.so2,
            'o3': self.o3,
            'aqi_value': self.aqi_value,
            'aqi_category': self.aqi_category,
            'is_alert': self.is_alert
        }

class Prediction(db.Model):
    """Prediction table storing AI model predictions"""
    __tablename__ = 'predictions'
    
    pred_id = db.Column(db.Integer, primary_key=True)
    reading_id = db.Column(db.Integer, db.ForeignKey('readings.reading_id'), nullable=False)
    
    # Prediction results
    predicted_aqi = db.Column(db.Float)
    predicted_class = db.Column(db.String(50))
    model_type = db.Column(db.String(50))  # 'linear_regression' or 'decision_tree'
    confidence_score = db.Column(db.Float)
    prediction_time = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'pred_id': self.pred_id,
            'reading_id': self.reading_id,
            'predicted_aqi': self.predicted_aqi,
            'predicted_class': self.predicted_class,
            'model_type': self.model_type,
            'confidence_score': self.confidence_score,
            'prediction_time': self.prediction_time.strftime('%Y-%m-%d %H:%M:%S')
        }

class ModelMetrics(db.Model):
    """Model performance metrics storage"""
    __tablename__ = 'model_metrics'
    
    metric_id = db.Column(db.Integer, primary_key=True)
    model_type = db.Column(db.String(50), nullable=False)
    training_date = db.Column(db.DateTime, default=datetime.utcnow)
    accuracy = db.Column(db.Float)
    precision = db.Column(db.Float)
    recall = db.Column(db.Float)
    rmse = db.Column(db.Float)
    mae = db.Column(db.Float)
    r2_score = db.Column(db.Float)
    
    def to_dict(self):
        return {
            'metric_id': self.metric_id,
            'model_type': self.model_type,
            'training_date': self.training_date.strftime('%Y-%m-%d %H:%M:%S'),
            'accuracy': self.accuracy,
            'precision': self.precision,
            'recall': self.recall,
            'rmse': self.rmse,
            'mae': self.mae,
            'r2_score': self.r2_score
        }