from flask import Blueprint, request, jsonify
from models.database import db, Reading, Location
from datetime import datetime, timedelta
from sqlalchemy import func

data_bp = Blueprint('data', __name__, url_prefix='/api')

@data_bp.route('/get_data', methods=['GET'])
def get_all_data():
    """
    Fetch all readings with location info
    Query params:
        - limit: Number of records (default: 100)
        - location_id: Filter by location (optional)
    """
    try:
        limit = request.args.get('limit', 100, type=int)
        location_id = request.args.get('location_id', type=int)
        
        query = Reading.query.join(Location)
        
        if location_id:
            query = query.filter(Reading.location_id == location_id)
        
        readings = query.order_by(
            Reading.timestamp.desc()
        ).limit(limit).all()
        
        result = [reading.to_dict() for reading in readings]
        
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

@data_bp.route('/filter_data', methods=['GET'])
def filter_data():
    """
    Filter readings by city and/or date range
    Query params:
        - city: City name (partial match supported)
        - start_date: YYYY-MM-DD
        - end_date: YYYY-MM-DD
        - limit: Number of records (default: 500)
    """
    try:
        city = request.args.get('city')
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        limit = request.args.get('limit', 500, type=int)
        
        query = Reading.query.join(Location)
        
        # Apply filters
        if city:
            query = query.filter(Location.city.ilike(f'%{city}%'))
        
        if start_date:
            start = datetime.strptime(start_date, '%Y-%m-%d')
            query = query.filter(Reading.timestamp >= start)
        
        if end_date:
            end = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)
            query = query.filter(Reading.timestamp < end)
        
        readings = query.order_by(
            Reading.timestamp.desc()
        ).limit(limit).all()
        
        result = [reading.to_dict() for reading in readings]
        
        return jsonify({
            'status': 'success',
            'count': len(result),
            'filters': {
                'city': city,
                'start_date': start_date,
                'end_date': end_date
            },
            'data': result
        }), 200
        
    except ValueError as ve:
        return jsonify({
            'status': 'error',
            'message': 'Invalid date format. Use YYYY-MM-DD'
        }), 400
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@data_bp.route('/locations', methods=['GET'])
def get_locations():
    """Get all available locations"""
    try:
        locations = Location.query.all()
        result = [loc.to_dict() for loc in locations]
        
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

@data_bp.route('/add_reading', methods=['POST'])
def add_reading():
    """
    Add a new reading (for ESP32 data ingestion)
    Expected JSON:
    {
        "city": "Mumbai",
        "state": "Maharashtra",
        "temperature": 30.5,
        "humidity": 65.0,
        "pm25": 45.0,
        "pm10": 80.0,
        "co": 2.5,
        "no2": 15.0,
        "so2": 10.0,
        "o3": 20.0
    }
    """
    try:
        data = request.get_json()
        
        # Get or create location
        location = Location.query.filter_by(
            city=data.get('city')
        ).first()
        
        if not location:
            location = Location(
                city=data.get('city'),
                state=data.get('state', ''),
                country=data.get('country', 'India'),
                latitude=data.get('latitude'),
                longitude=data.get('longitude')
            )
            db.session.add(location)
            db.session.commit()
        
        # Calculate AQI (simplified)
        aqi_value = calculate_aqi(data)
        aqi_category = get_aqi_category(aqi_value)
        is_alert = aqi_value > 200
        
        # Create reading
        reading = Reading(
            location_id=location.location_id,
            temperature=data.get('temperature'),
            humidity=data.get('humidity'),
            pm25=data.get('pm25'),
            pm10=data.get('pm10'),
            co=data.get('co'),
            no2=data.get('no2'),
            so2=data.get('so2'),
            o3=data.get('o3'),
            aqi_value=aqi_value,
            aqi_category=aqi_category,
            is_alert=is_alert
        )
        
        db.session.add(reading)
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Reading added successfully',
            'reading': reading.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

def calculate_aqi(data):
    """Calculate AQI from pollutant values"""
    # Simplified AQI calculation
    # In production, use EPA's breakpoint methodology
    aqi_values = []
    
    if data.get('pm25'):
        aqi_values.append(data['pm25'] * 0.5)
    if data.get('pm10'):
        aqi_values.append(data['pm10'] * 0.3)
    if data.get('co'):
        aqi_values.append(data['co'] * 10)
    if data.get('no2'):
        aqi_values.append(data['no2'] * 0.2)
    if data.get('so2'):
        aqi_values.append(data['so2'] * 0.15)
    if data.get('o3'):
        aqi_values.append(data['o3'] * 0.1)
    
    if aqi_values:
        return int(max(aqi_values))
    return 0

def get_aqi_category(aqi):
    """Get AQI category based on value"""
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