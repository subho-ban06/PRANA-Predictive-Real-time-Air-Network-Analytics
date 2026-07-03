# view_db.py
import sqlite3
import pandas as pd
from datetime import datetime

def view_database():
    """View all data in the SQLite database"""
    
    # Connect to database
    conn = sqlite3.connect('air_quality.db')
    
    print("=" * 60)
    print("📊 AIR QUALITY DATABASE VIEWER")
    print("=" * 60)
    
    # Check if tables exist
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [t[0] for t in cursor.fetchall()]
    
    if not tables:
        print("\n⚠️ No tables found in database!")
        print("\n📌 To fix this:")
        print("   1. Run: python init_db.py")
        print("   2. Or run your Flask app: python app.py")
        print("   3. Then ESP32 will send data")
        conn.close()
        return
    
    print(f"\n📋 Tables found: {', '.join(tables)}")
    
    # 1. View all locations
    if 'locations' in tables:
        print("\n📍 LOCATIONS:")
        print("-" * 60)
        try:
            locations = pd.read_sql_query("SELECT * FROM locations", conn)
            if not locations.empty:
                print(locations.to_string(index=False))
            else:
                print("No locations found")
        except Exception as e:
            print(f"Error: {e}")
    else:
        print("\n📍 LOCATIONS: Table not found")
    
    # 2. View all readings
    if 'readings' in tables:
        print("\n📊 READINGS (Last 20):")
        print("-" * 60)
        try:
            readings = pd.read_sql_query("""
                SELECT 
                    r.reading_id,
                    l.city,
                    r.timestamp,
                    r.temperature,
                    r.humidity,
                    r.pm25,
                    r.pm10,
                    r.co,
                    r.no2,
                    r.so2,
                    r.o3,
                    r.aqi_value,
                    r.aqi_category
                FROM readings r
                LEFT JOIN locations l ON r.location_id = l.location_id
                ORDER BY r.timestamp DESC
                LIMIT 20
            """, conn)
            
            if not readings.empty:
                print(readings.to_string(index=False))
                print(f"\n✅ Total readings in database: {len(readings)}")
            else:
                print("No readings found - ESP32 hasn't sent data yet")
        except Exception as e:
            print(f"Error: {e}")
    else:
        print("\n📊 READINGS: Table not found")
    
    # 3. View statistics
    if 'readings' in tables:
        print("\n📈 STATISTICS:")
        print("-" * 60)
        try:
            stats = pd.read_sql_query("""
                SELECT 
                    COUNT(*) as total_readings,
                    AVG(aqi_value) as avg_aqi,
                    MIN(aqi_value) as min_aqi,
                    MAX(aqi_value) as max_aqi,
                    COUNT(DISTINCT location_id) as total_locations
                FROM readings
            """, conn)
            
            if not stats.empty and stats['total_readings'].iloc[0] > 0:
                print(f"Total Readings: {stats['total_readings'].iloc[0]}")
                
                # Check if avg_aqi is not None
                avg_aqi = stats['avg_aqi'].iloc[0]
                if avg_aqi is not None:
                    print(f"Average AQI: {avg_aqi:.2f}")
                else:
                    print("Average AQI: N/A")
                
                # Check if min_aqi is not None
                min_aqi = stats['min_aqi'].iloc[0]
                if min_aqi is not None:
                    print(f"Min AQI: {min_aqi:.2f}")
                else:
                    print("Min AQI: N/A")
                
                # Check if max_aqi is not None
                max_aqi = stats['max_aqi'].iloc[0]
                if max_aqi is not None:
                    print(f"Max AQI: {max_aqi:.2f}")
                else:
                    print("Max AQI: N/A")
                
                print(f"Total Locations: {stats['total_locations'].iloc[0]}")
            else:
                print("No data available")
        except Exception as e:
            print(f"Error: {e}")
    else:
        print("\n📈 STATISTICS: Table not found")
    
    # 4. View category distribution
    if 'readings' in tables:
        print("\n📊 AQI CATEGORY DISTRIBUTION:")
        print("-" * 60)
        try:
            categories = pd.read_sql_query("""
                SELECT 
                    aqi_category,
                    COUNT(*) as count
                FROM readings
                GROUP BY aqi_category
                ORDER BY count DESC
            """, conn)
            
            if not categories.empty:
                print(categories.to_string(index=False))
            else:
                print("No data available")
        except Exception as e:
            print(f"Error: {e}")
    else:
        print("\n📊 AQI CATEGORY DISTRIBUTION: Table not found")
    
    # 5. View predictions (if any)
    if 'predictions' in tables:
        print("\n🤖 PREDICTIONS:")
        print("-" * 60)
        try:
            predictions = pd.read_sql_query("""
                SELECT 
                    pred_id,
                    reading_id,
                    predicted_aqi,
                    predicted_class,
                    model_type,
                    confidence_score,
                    prediction_time
                FROM predictions
                ORDER BY prediction_time DESC
                LIMIT 10
            """, conn)
            
            if not predictions.empty:
                print(predictions.to_string(index=False))
            else:
                print("No predictions found")
        except Exception as e:
            print(f"Error: {e}")
    else:
        print("\n🤖 PREDICTIONS: Table not found")
    
    conn.close()
    print("\n" + "=" * 60)
    print("✅ Database view complete!")

if __name__ == "__main__":
    view_database()