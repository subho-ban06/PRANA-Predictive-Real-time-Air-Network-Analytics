"""
============================================================
  TEST PREDICTION API
  Test AQI predictions with sample data
============================================================
"""

import requests
import json

# API URL (update if your Flask is running on a different IP)
API_URL = "http://172.19.105.242:5000/api/predict"

# Sample test data (based on Kolkata air quality)
test_data = {
    "temperature": 28.0,
    "humidity": 65.0,
    "pm25": 75.0,      # PM2.5 concentration (µg/m³)
    "pm10": 120.0,     # PM10 concentration (µg/m³)
    "co": 5.0,         # Carbon Monoxide (ppm)
    "no2": 25.0,       # Nitrogen Dioxide (ppb)
    "so2": 20.0,       # Sulphur Dioxide (ppb)
    "o3": 40.0         # Ozone (ppb)
}

print("=" * 60)
print("🧪 TESTING PREDICTION API")
print("=" * 60)
print("\n📤 Sending data to API:")
print(json.dumps(test_data, indent=2))
print()

try:
    # Send POST request
    response = requests.post(API_URL, json=test_data, timeout=10)
    
    if response.status_code == 200:
        result = response.json()
        print("✅ PREDICTION SUCCESSFUL!\n")
        print("📊 Predictions:")
        print("-" * 50)
        
        for model_name, pred in result['predictions'].items():
            print(f"\n🔮 {model_name.replace('_', ' ').title()}:")
            
            if pred['type'] == 'regression':
                aqi = pred['predicted_aqi']
                category = pred['category']
                confidence = pred['confidence']
                
                # Color code based on AQI
                if aqi <= 50:
                    status = "🟢 Good"
                elif aqi <= 100:
                    status = "🟡 Moderate"
                elif aqi <= 150:
                    status = "🟠 Unhealthy for Sensitive"
                elif aqi <= 200:
                    status = "🔴 Unhealthy"
                elif aqi <= 300:
                    status = "🟣 Very Unhealthy"
                else:
                    status = "⚫ Hazardous"
                
                print(f"  Predicted AQI: {aqi:.1f}")
                print(f"  Category: {category}")
                print(f"  Status: {status}")
                print(f"  Confidence: {confidence:.1%}")
            else:
                print(f"  Category: {pred.get('category', 'Unknown')}")
                print(f"  Confidence: {pred.get('confidence', 0):.1%}")
        
        print("\n" + "-" * 50)
        print(f"⏰ Timestamp: {result.get('timestamp', 'N/A')}")
        
    else:
        print(f"❌ Error: {response.status_code}")
        print(f"Response: {response.text}")
        
except requests.exceptions.ConnectionError:
    print("❌ Connection Error!")
    print("   Make sure Flask is running: python app.py")
    
except Exception as e:
    print(f"❌ Error: {e}")

print("\n" + "=" * 60)

# Test with different scenarios
print("\n🔄 Testing multiple scenarios...")
print("=" * 60)

scenarios = [
    {
        "name": "🟢 Clean Air",
        "data": {
            "temperature": 25, "humidity": 50,
            "pm25": 10, "pm10": 20,
            "co": 0.5, "no2": 5, "so2": 3, "o3": 10
        }
    },
    {
        "name": "🟡 Moderate Air",
        "data": {
            "temperature": 28, "humidity": 60,
            "pm25": 45, "pm10": 80,
            "co": 2.5, "no2": 15, "so2": 10, "o3": 20
        }
    },
    {
        "name": "🔴 Unhealthy Air (Kolkata-like)",
        "data": {
            "temperature": 28, "humidity": 65,
            "pm25": 75, "pm10": 120,
            "co": 5.0, "no2": 25, "so2": 20, "o3": 40
        }
    },
    {
        "name": "⚫ Hazardous Air",
        "data": {
            "temperature": 35, "humidity": 75,
            "pm25": 250, "pm10": 400,
            "co": 15.0, "no2": 80, "so2": 50, "o3": 80
        }
    }
]

for scenario in scenarios:
    print(f"\n{scenario['name']}")
    print("-" * 40)
    
    try:
        response = requests.post(API_URL, json=scenario['data'], timeout=5)
        if response.status_code == 200:
            result = response.json()
            predictions = result['predictions']
            
            # Get Random Forest prediction (best model)
            rf_pred = predictions.get('random_forest_regressor', {})
            if rf_pred and rf_pred.get('type') == 'regression':
                aqi = rf_pred.get('predicted_aqi', 0)
                category = rf_pred.get('category', 'Unknown')
                print(f"  🧠 Random Forest Prediction:")
                print(f"     AQI: {aqi:.1f} ({category})")
            else:
                # Fallback to any regression model
                for model_name, pred in predictions.items():
                    if pred.get('type') == 'regression':
                        print(f"  🧠 {model_name.replace('_', ' ').title()}:")
                        print(f"     AQI: {pred.get('predicted_aqi', 0):.1f} ({pred.get('category', 'Unknown')})")
                        break
        else:
            print(f"  ❌ Error: {response.status_code}")
    except Exception as e:
        print(f"  ❌ Error: {e}")

print("\n" + "=" * 60)
print("✅ Testing Complete!")