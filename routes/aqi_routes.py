from flask import Blueprint, request, jsonify
from models.database import db, Reading, Location
from sqlalchemy import func, extract
from datetime import datetime, timedelta
import numpy as np

aqi_bp = Blueprint('aqi', __name__, url_prefix='/api')

@aqi_bp.route('/aqi_summary', methods=['GET'])
def get_aqi_summary():
    """
    Get KPI summary data
    Query params:
        - days: Number of days to analyze (default: 7)
        - city: Filter by city (optional)
    """
    try:
        days = request.args.get('days', 7, type=int)
        city = request.args.get('city')
        
        # Date range
        start_date = datetime.utcnow() - timedelta(days=days)
        
        # Build query
        query = Reading.query.join(Location)
        
        if city:
            query = query.filter(Location.city.ilike(f'%{city}%'))
        
        query = query.filter(Reading.timestamp >= start_date)
        
        # 1. Average AQI
        avg_aqi = query.with_entities(
            func.avg(Reading.aqi_value)
        ).scalar() or 0
        
        # 2. Max AQI
        max_aqi = query.with_entities(
            func.max(Reading.aqi_value)
        ).scalar() or 0
        
        # 3. Min AQI
        min_aqi = query.with_entities(
            func.min(Reading.aqi_value)
        ).scalar() or 0
        
        # 4. Peak pollution hour
        peak_hour = db.session.query(
            extract('hour', Reading.timestamp).label('hour'),
            func.avg(Reading.aqi_value).label('avg_aqi')
        ).join(Location)\
         .filter(Reading.timestamp >= start_date)\
         .group_by('hour')\
         .order_by(func.avg(Reading.aqi_value).desc())\
         .first()
        
        # 5. Safe vs Hazardous days
        safe_days = query.with_entities(
            func.count(func.distinct(func.date(Reading.timestamp)))
        ).filter(Reading.aqi_value <= 100).scalar() or 0
        
        hazardous_days = query.with_entities(
            func.count(func.distinct(func.date(Reading.timestamp)))
        ).filter(Reading.aqi_value > 300).scalar() or 0
        
        # 6. Pollutant trends (daily averages)
        trends = db.session.query(
            func.date(Reading.timestamp).label('date'),
            func.avg(Reading.aqi_value).label('avg_aqi'),
            func.avg(Reading.pm25).label('avg_pm25'),
            func.avg(Reading.pm10).label('avg_pm10'),
            func.avg(Reading.co).label('avg_co'),
            func.avg(Reading.no2).label('avg_no2'),
            func.avg(Reading.so2).label('avg_so2'),
            func.avg(Reading.o3).label('avg_o3')
        ).join(Location)\
         .filter(Reading.timestamp >= (datetime.utcnow() - timedelta(days=days)))\
         .group_by(func.date(Reading.timestamp))\
         .order_by(func.date(Reading.timestamp))\
         .all()
        
        # 7. Category distribution
        category_counts = db.session.query(
            Reading.aqi_category,
            func.count(Reading.aqi_category).label('count')
        ).join(Location)\
         .filter(Reading.timestamp >= start_date)\
         .group_by(Reading.aqi_category)\
         .all()
        
        return jsonify({
            'status': 'success',
            'data': {
                'period': f'Last {days} days',
                'average_aqi': round(float(avg_aqi), 2),
                'max_aqi': round(float(max_aqi), 2),
                'min_aqi': round(float(min_aqi), 2),
                'peak_pollution_hour': int(peak_hour[0]) if peak_hour else None,
                'peak_aqi_value': round(float(peak_hour[1]), 2) if peak_hour else None,
                'safe_days': safe_days,
                'hazardous_days': hazardous_days,
                'total_days': safe_days + hazardous_days,
                'category_distribution': [
                    {
                        'category': cat[0] or 'Unknown',
                        'count': cat[1]
                    } for cat in category_counts
                ],
                'trends': [
                    {
                        'date': str(t[0]),
                        'aqi': round(float(t[1]), 2) if t[1] else 0,
                        'pm25': round(float(t[2]), 2) if t[2] else 0,
                        'pm10': round(float(t[3]), 2) if t[3] else 0,
                        'co': round(float(t[4]), 2) if t[4] else 0,
                        'no2': round(float(t[5]), 2) if t[5] else 0,
                        'so2': round(float(t[6]), 2) if t[6] else 0,
                        'o3': round(float(t[7]), 2) if t[7] else 0
                    } for t in trends
                ]
            }
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@aqi_bp.route('/aqi_forecast', methods=['GET'])
def get_aqi_forecast():
    """
    Get AQI forecast based on historical patterns
    Query params:
        - hours: Forecast horizon in hours (default: 24)
        - city: Filter by city (optional)
    """
    try:
        hours = request.args.get('hours', 24, type=int)
        city = request.args.get('city')
        
        # Get historical data
        query = Reading.query.join(Location)
        
        if city:
            query = query.filter(Location.city.ilike(f'%{city}%'))
        
        # Get last 7 days of data for pattern
        historical = query.filter(
            Reading.timestamp >= (datetime.utcnow() - timedelta(days=7))
        ).order_by(Reading.timestamp).all()
        
        if not historical:
            return jsonify({
                'status': 'error',
                'message': 'No historical data available for forecasting'
            }), 404
        
        # Simple forecasting (average by hour)
        hour_pattern = {}
        for reading in historical:
            hour = reading.timestamp.hour
            if hour not in hour_pattern:
                hour_pattern[hour] = []
            hour_pattern[hour].append(reading.aqi_value)
        
        # Calculate hourly averages
        hour_avg = {
            hour: np.mean(values) 
            for hour, values in hour_pattern.items()
        }
        
        # Generate forecast
        forecast = []
        current_time = datetime.utcnow()
        
        for i in range(hours):
            future_time = current_time + timedelta(hours=i+1)
            hour = future_time.hour
            
            # Use historical pattern or default
            predicted_aqi = hour_avg.get(hour, 100)
            
            # Add some randomness for realism
            predicted_aqi += np.random.normal(0, 5)
            predicted_aqi = max(0, min(500, predicted_aqi))
            
            forecast.append({
                'timestamp': future_time.strftime('%Y-%m-%d %H:%M:%S'),
                'hour': hour,
                'predicted_aqi': round(float(predicted_aqi), 2),
                'category': get_aqi_category(predicted_aqi)
            })
        
        return jsonify({
            'status': 'success',
            'forecast_hours': hours,
            'data': forecast
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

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