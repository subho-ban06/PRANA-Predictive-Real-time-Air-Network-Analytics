import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Application configuration"""
    
    # Secret key for session management
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-123456')
    
    # Database configuration (SQLite for development)
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL', 
        f'sqlite:///{os.path.join(BASE_DIR, "air_quality.db")}'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Debug mode
    DEBUG = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    
    # AQI Thresholds (as per EPA standards)
    AQI_THRESHOLDS = {
        'good': 50,
        'moderate': 100,
        'unhealthy_sensitive': 150,
        'unhealthy': 200,
        'very_unhealthy': 300,
        'hazardous': 500
    }
    
    # Pollutant limits
    POLLUTANT_LIMITS = {
        'pm25': 250,   # µg/m³
        'pm10': 500,   # µg/m³
        'co': 50,      # ppm
        'no2': 100,    # ppb
        'so2': 100,    # ppb
        'o3': 100      # ppb
    }