"""
============================================================
  IMPORT KOLKATA DATA TO DATABASE
  Load your historical data into the database
============================================================
"""

import sqlite3
import pandas as pd
from datetime import datetime
import numpy as np

def import_kolkata_data():
    """Import Kolkata data into database"""
    
    # Load CSV
    df = pd.read_csv('air_quality_historical.csv')
    print(f"📊 Loaded {len(df)} records from CSV")
    
    # Clean data
    df = df.replace('', np.nan)
    df = df.replace(',,,', np.nan)
    
    # Convert date
    df['date'] = pd.to_datetime(df['date'], format='%d-%m-%Y', errors='coerce')
    
    # Convert numeric columns
    pollutant_cols = ['pm10', 'pm2_5', 'carbon_monoxide', 'nitrogen_dioxide', 
                     'sulphur_dioxide', 'ozone', 'us_aqi', 'european_aqi']
    
    for col in pollutant_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # Drop rows with no data
    df = df.dropna(subset=['date', 'pm10', 'pm2_5'], how='all')
    
    # Connect to database
    conn = sqlite3.connect('air_quality.db')
    cursor = conn.cursor()
    
    # Check if location exists
    cursor.execute("SELECT location_id FROM locations WHERE city = 'Kolkata'")
    location = cursor.fetchone()
    
    if not location:
        # Add Kolkata location
        cursor.execute('''
        INSERT INTO locations (city, state, country, latitude, longitude)
        VALUES (?, ?, ?, ?, ?)
        ''', ('Kolkata', 'West Bengal', 'India', 22.5726, 88.3639))
        conn.commit()
        location_id = cursor.lastrowid
        print(f"✅ Added location: Kolkata (ID: {location_id})")
    else:
        location_id = location[0]
        print(f"✅ Location exists: Kolkata (ID: {location_id})")
    
    # Insert readings
    inserted = 0
    for _, row in df.iterrows():
        try:
            # Calculate AQI
            aqi = row.get('us_aqi', 0)
            if pd.isna(aqi) or aqi == 0:
                # Use European AQI as fallback
                aqi = row.get('european_aqi', 0)
            if pd.isna(aqi) or aqi == 0:
                # Calculate from pollutants
                aqi = calculate_aqi_from_pollutants(row)
            
            # Get category
            if aqi <= 50:
                category = 'Good'
            elif aqi <= 100:
                category = 'Moderate'
            elif aqi <= 150:
                category = 'Unhealthy for Sensitive'
            elif aqi <= 200:
                category = 'Unhealthy'
            elif aqi <= 300:
                category = 'Very Unhealthy'
            else:
                category = 'Hazardous'
            
            # Insert reading
            cursor.execute('''
            INSERT INTO readings (
                location_id, timestamp, temperature, humidity,
                pm25, pm10, co, no2, so2, o3,
                aqi_value, aqi_category
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                location_id,
                row['date'].strftime('%Y-%m-%d %H:%M:%S'),
                28.0,  # Default temperature
                65.0,  # Default humidity
                row.get('pm2_5', 0) or 0,
                row.get('pm10', 0) or 0,
                row.get('carbon_monoxide', 0) or 0,
                row.get('nitrogen_dioxide', 0) or 0,
                row.get('sulphur_dioxide', 0) or 0,
                row.get('ozone', 0) or 0,
                aqi,
                category
            ))
            inserted += 1
            
            if inserted % 100 == 0:
                print(f"  Inserted {inserted} readings...")
                
        except Exception as e:
            print(f"  ⚠️ Error inserting row: {e}")
            continue
    
    conn.commit()
    conn.close()
    
    print(f"\n✅ Imported {inserted} readings for Kolkata!")
    
    # Show statistics
    conn = sqlite3.connect('air_quality.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM readings")
    total = cursor.fetchone()[0]
    print(f"\n📊 Total readings in database: {total}")
    
    cursor.execute("SELECT MIN(aqi_value), MAX(aqi_value), AVG(aqi_value) FROM readings")
    min_aqi, max_aqi, avg_aqi = cursor.fetchone()
    print(f"   AQI Range: {min_aqi:.0f} - {max_aqi:.0f}")
    print(f"   Average AQI: {avg_aqi:.1f}")
    
    conn.close()

def calculate_aqi_from_pollutants(row):
    """Calculate AQI from individual pollutants"""
    aqi_values = []
    
    pm25 = row.get('pm2_5', 0)
    pm10 = row.get('pm10', 0)
    
    if pd.notna(pm25) and pm25 > 0:
        aqi_values.append(pm25 * 0.5)
    if pd.notna(pm10) and pm10 > 0:
        aqi_values.append(pm10 * 0.3)
    
    if aqi_values:
        return max(aqi_values)
    return 0

if __name__ == "__main__":
    import_kolkata_data()