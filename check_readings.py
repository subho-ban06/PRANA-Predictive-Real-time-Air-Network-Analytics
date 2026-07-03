# check_readings.py
import sqlite3
import pandas as pd

conn = sqlite3.connect('air_quality.db')

print("=" * 60)
print("📊 DATABASE CHECK")
print("=" * 60)

# Check locations
print("\n📍 LOCATIONS:")
locations = pd.read_sql_query("SELECT * FROM locations", conn)
print(locations.to_string(index=False))

# Check readings per location
print("\n📊 READINGS PER LOCATION:")
readings_count = pd.read_sql_query("""
    SELECT 
        l.city,
        COUNT(r.reading_id) as total_readings,
        MIN(r.aqi_value) as min_aqi,
        MAX(r.aqi_value) as max_aqi,
        AVG(r.aqi_value) as avg_aqi
    FROM locations l
    LEFT JOIN readings r ON l.location_id = r.location_id
    GROUP BY l.location_id
""", conn)
print(readings_count.to_string(index=False))

# Check orphaned readings
orphaned = pd.read_sql_query("""
    SELECT COUNT(*) as orphaned_count
    FROM readings 
    WHERE location_id NOT IN (SELECT location_id FROM locations)
""", conn)

if orphaned['orphaned_count'].iloc[0] > 0:
    print(f"\n⚠️ Found {orphaned['orphaned_count'].iloc[0]} readings without a location!")
    print("   Run this SQL to fix:")
    print("   UPDATE readings SET location_id = 1 WHERE location_id NOT IN (SELECT location_id FROM locations);")

# Show sample readings
print("\n📊 SAMPLE READINGS (Last 5):")
sample = pd.read_sql_query("""
    SELECT 
        r.reading_id,
        l.city,
        r.timestamp,
        r.aqi_value,
        r.aqi_category
    FROM readings r
    LEFT JOIN locations l ON r.location_id = l.location_id
    ORDER BY r.timestamp DESC
    LIMIT 5
""", conn)
print(sample.to_string(index=False))

conn.close()
print("\n" + "=" * 60)