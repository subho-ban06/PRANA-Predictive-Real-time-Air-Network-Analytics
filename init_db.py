# init_db.py
import sqlite3
from datetime import datetime

def init_database():
    """Initialize database with tables"""
    
    conn = sqlite3.connect('air_quality.db')
    cursor = conn.cursor()
    
    # Create locations table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS locations (
        location_id INTEGER PRIMARY KEY AUTOINCREMENT,
        city TEXT NOT NULL,
        state TEXT,
        country TEXT DEFAULT 'India',
        latitude REAL,
        longitude REAL,
        population INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Create readings table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS readings (
        reading_id INTEGER PRIMARY KEY AUTOINCREMENT,
        location_id INTEGER NOT NULL,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        temperature REAL,
        humidity REAL,
        pm25 REAL,
        pm10 REAL,
        co REAL,
        no2 REAL,
        so2 REAL,
        o3 REAL,
        aqi_value INTEGER,
        aqi_category TEXT,
        is_alert BOOLEAN DEFAULT 0,
        FOREIGN KEY (location_id) REFERENCES locations(location_id)
    )
    ''')
    
    # Create predictions table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS predictions (
        pred_id INTEGER PRIMARY KEY AUTOINCREMENT,
        reading_id INTEGER NOT NULL,
        predicted_aqi REAL,
        predicted_class TEXT,
        model_type TEXT,
        confidence_score REAL,
        prediction_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (reading_id) REFERENCES readings(reading_id)
    )
    ''')
    
    # Create model_metrics table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS model_metrics (
        metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
        model_type TEXT NOT NULL,
        training_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        accuracy REAL,
        precision REAL,
        recall REAL,
        rmse REAL,
        mae REAL,
        r2_score REAL
    )
    ''')
    
    conn.commit()
    
    # Verify tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    
    print("✅ Tables created successfully!")
    print("\n📋 Tables in database:")
    for table in tables:
        print(f"  - {table[0]}")
    
    conn.close()
    
    print("\n💡 Now add some data:")
    print("   1. Run your Flask app: python app.py")
    print("   2. ESP32 will send data")
    print("   3. Or add sample data with seed_data.py")

if __name__ == "__main__":
    init_database()