"""
============================================================
  PRANA AIR QUALITY MONITORING SYSTEM - FLASK API
  Main Application Entry Point
============================================================
"""

from flask import Flask, jsonify
from flask_cors import CORS
from config import Config
from models.database import db
from routes.data_routes import data_bp
from routes.aqi_routes import aqi_bp
from routes.prediction_routes import pred_bp

def create_app():
    """Create and configure the Flask application"""
    
    app = Flask(__name__)
    app.config.from_object(Config)
    
    # Initialize extensions
    db.init_app(app)
    CORS(app)  # Enable CORS for all routes
    
    # Register blueprints
    app.register_blueprint(data_bp)
    app.register_blueprint(aqi_bp)
    app.register_blueprint(pred_bp)
    
    # ============================================================
    #  ROOT ROUTE - Welcome Page
    # ============================================================
    @app.route('/')
    def home():
        """Welcome page with API information"""
        return jsonify({
            'message': '🌍 Air Quality Monitoring System API',
            'version': '1.0.0',
            'status': 'running',
            'endpoints': {
                'locations': '/api/locations (GET)',
                'get_data': '/api/get_data (GET)',
                'filter_data': '/api/filter_data?city=Mumbai (GET)',
                'aqi_summary': '/api/aqi_summary (GET)',
                'add_reading': '/api/add_reading (POST)',
                'predict': '/api/predict (POST)',
                'predictions_history': '/api/predictions/history (GET)',
                'model_info': '/api/model_info (GET)'
            },
            'model_info': {
                'status': 'trained',
                'records': 1291,
                'features': 19,
                'aqi_range': '14 - 244',
                'average_aqi': 84.7,
                'accuracy': 'R² = 0.975'
            }
        })
    
    # ============================================================
    #  CREATE DATABASE TABLES
    # ============================================================
    with app.app_context():
        db.create_all()
        print("✅ Database tables created successfully!")
    
    return app


# ============================================================
#  RUN APPLICATION
# ============================================================
if __name__ == '__main__':
    app = create_app()
    app.run(
        debug=True,
        host='0.0.0.0',
        port=5000
    )