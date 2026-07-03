"""
============================================================
  AIR QUALITY MONITORING DASHBOARD - FIXED VERSION
============================================================
"""

import streamlit as st
import pandas as pd
import requests
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time

# ============================================================
#  PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="PRANA- Air Quality Monitoring Dashboard",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
#  API CONFIGURATION
# ============================================================

API_BASE_URL = "http://172.19.105.242:5000/api"

# ============================================================
#  FUNCTIONS
# ============================================================

@st.cache_data(ttl=10)
def fetch_locations():
    """Fetch all locations from API"""
    try:
        response = requests.get(f"{API_BASE_URL}/locations", timeout=5)
        if response.status_code == 200:
            data = response.json()
            if 'data' in data and data['data']:
                return pd.DataFrame(data['data'])
        return pd.DataFrame()
    except Exception as e:
        st.error(f"Error fetching locations: {e}")
        return pd.DataFrame()

@st.cache_data(ttl=10)
def fetch_readings(limit=100, city=None):
    """Fetch sensor readings from API"""
    try:
        if city:
            url = f"{API_BASE_URL}/filter_data?city={city}&limit={limit}"
        else:
            url = f"{API_BASE_URL}/get_data?limit={limit}"
        
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            data = response.json()
            if 'data' in data and data['data']:
                df = pd.DataFrame(data['data'])
                
                # Debug: Print columns
                st.sidebar.write("📊 Columns received:", list(df.columns))
                
                # Rename columns if needed
                # Check for common column name variations
                column_mapping = {
                    'aqi_value': 'aqi',
                    'AQI': 'aqi',
                    'aqi': 'aqi',
                    'aqi_category': 'category',
                    'AQI_Category': 'category',
                    'category': 'category',
                    'temperature': 'temperature',
                    'humidity': 'humidity',
                    'pm25': 'pm25',
                    'pm10': 'pm10'
                }
                
                # Rename columns if they exist
                for old, new in column_mapping.items():
                    if old in df.columns and new not in df.columns:
                        df.rename(columns={old: new}, inplace=True)
                
                return df
        return pd.DataFrame()
    except Exception as e:
        st.error(f"Error fetching readings: {e}")
        return pd.DataFrame()

@st.cache_data(ttl=10)
def fetch_summary():
    """Fetch AQI summary from API"""
    try:
        response = requests.get(f"{API_BASE_URL}/aqi_summary", timeout=5)
        if response.status_code == 200:
            data = response.json()
            if 'data' in data:
                return data['data']
        return None
    except Exception as e:
        st.error(f"Error fetching summary: {e}")
        return None

def get_aqi_color(aqi):
    """Return color based on AQI value"""
    if aqi <= 50:
        return "🟢", "Good", "#00e676"
    elif aqi <= 100:
        return "🟡", "Moderate", "#ffeb3b"
    elif aqi <= 150:
        return "🟠", "Unhealthy for Sensitive", "#ff9800"
    elif aqi <= 200:
        return "🔴", "Unhealthy", "#f44336"
    elif aqi <= 300:
        return "🟣", "Very Unhealthy", "#9c27b0"
    else:
        return "⚫", "Hazardous", "#212121"

# ============================================================
#  SIDEBAR
# ============================================================

with st.sidebar:
    st.title("🌍 Air Quality")
    st.markdown("---")
    
    # Filters
    st.subheader("📊 Filters")
    
    # City filter
    locations_df = fetch_locations()
    if not locations_df.empty and 'city' in locations_df.columns:
        cities = locations_df['city'].tolist()
        selected_city = st.selectbox("Select City", ["All"] + cities)
    else:
        selected_city = "All"
        st.info("No locations found. Waiting for data...")
    
    # Date range
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Start", datetime.now() - timedelta(days=7))
    with col2:
        end_date = st.date_input("End", datetime.now())
    
    # Refresh rate
    refresh_rate = st.selectbox(
        "Refresh Rate",
        ["5 seconds", "10 seconds", "30 seconds", "60 seconds", "Manual"]
    )
    
    refresh_map = {
        "5 seconds": 5,
        "10 seconds": 10,
        "30 seconds": 30,
        "60 seconds": 60,
        "Manual": 0
    }
    
    st.markdown("---")
    
    # Status
    st.subheader("📡 Status")
    if st.button("🔄 Refresh Now"):
        st.cache_data.clear()
        st.rerun()
    
    # System info
    st.markdown("---")
    st.caption(f"🔄 Last updated: {datetime.now().strftime('%H:%M:%S')}")
    st.caption(f"📡 API: {API_BASE_URL}")

# ============================================================
#  MAIN CONTENT
# ============================================================

st.title("🌍 PRANA-Predictive Real-time Air Network Analytics")
st.caption("Real-time air quality data from ESP32 sensors")

# Fetch data
city = None if selected_city == "All" else selected_city
df = fetch_readings(limit=200, city=city)
summary = fetch_summary()

# Display debug info
if df.empty:
    st.warning("⚠️ No data available. Waiting for ESP32 to send data...")
    st.info("💡 Tips:")
    st.info("1. Make sure your ESP32 is running")
    st.info("2. Check WiFi connection")
    st.info("3. Verify Flask API is running")
    st.info("4. Data should appear automatically")
    
    # Show what's in the database
    try:
        response = requests.get(f"{API_BASE_URL}/get_data", timeout=5)
        if response.status_code == 200:
            st.success("✅ API is responding!")
            data = response.json()
            st.write("API Response:", data)
    except:
        st.error("❌ Cannot connect to API. Make sure Flask is running!")
else:
    # ============================================================
    #  ALERTS SECTION
    # ============================================================
    
    if 'aqi' in df.columns:
        latest = df.iloc[0]
        aqi = latest.get('aqi', 0)
        
        if aqi > 300:
            st.markdown(f"""
            <div style="background-color:#f8d7da;padding:20px;border-radius:10px;border-left:5px solid #dc3545;">
                <h3 style="color:#721c24;">🚨 HAZARDOUS AIR QUALITY ALERT!</h3>
                <p style="color:#721c24;">AQI: {aqi} - Immediate action required!</p>
                <p style="color:#721c24;">Location: {latest.get('location', 'Unknown')}</p>
            </div>
            """, unsafe_allow_html=True)
        elif aqi > 200:
            st.markdown(f"""
            <div style="background-color:#fff3cd;padding:20px;border-radius:10px;border-left:5px solid #ffc107;">
                <h3 style="color:#856404;">⚠️ UNHEALTHY AIR QUALITY</h3>
                <p style="color:#856404;">AQI: {aqi} - Limit outdoor activities</p>
                <p style="color:#856404;">Location: {latest.get('location', 'Unknown')}</p>
            </div>
            """, unsafe_allow_html=True)
        elif aqi > 100:
            st.markdown(f"""
            <div style="background-color:#fff3cd;padding:15px;border-radius:10px;border-left:5px solid #ffc107;">
                <p style="color:#856404;">⚠️ Moderate AQI: {aqi} - Sensitive groups should limit outdoor activities</p>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div style="background-color:#d4edda;padding:15px;border-radius:10px;border-left:5px solid #28a745;">
                <p style="color:#155724;">✅ Good Air Quality! AQI: {aqi}</p>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.warning("⚠️ No 'aqi' column found in data. Showing raw data:")
        st.dataframe(df)

    # ============================================================
    #  KPI CARDS
    # ============================================================
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        if 'aqi' in df.columns:
            current_aqi = df['aqi'].iloc[0] if not df.empty else 0
            emoji, category, color = get_aqi_color(current_aqi)
            st.markdown(f"""
            <div style="background:linear-gradient(135deg,#4facfe 0%,#00f2fe 100%);padding:20px;border-radius:15px;color:white;box-shadow:0 4px 15px rgba(0,0,0,0.1);">
                <h6 style="margin:0;color:#ddd;">Current AQI</h6>
                <h1 style="margin:0;color:white;font-size:2.5rem;">{current_aqi}</h1>
                <p style="margin:0;color:{color};font-weight:bold;">{emoji} {category}</p>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.info("No AQI data")
    
    with col2:
        if 'aqi' in df.columns:
            avg_aqi = df['aqi'].mean()
            st.markdown(f"""
            <div style="background:linear-gradient(135deg,#11998e 0%,#38ef7d 100%);padding:20px;border-radius:15px;color:white;box-shadow:0 4px 15px rgba(0,0,0,0.1);">
                <h6 style="margin:0;color:#ddd;">Average AQI</h6>
                <h1 style="margin:0;color:white;">{avg_aqi:.1f}</h1>
                <p style="margin:0;color:#ddd;">Last 24 hours</p>
            </div>
            """, unsafe_allow_html=True)
    
    with col3:
        if 'aqi' in df.columns:
            max_aqi = df['aqi'].max()
            st.markdown(f"""
            <div style="background:linear-gradient(135deg,#f2994a 0%,#f2c94c 100%);padding:20px;border-radius:15px;color:white;box-shadow:0 4px 15px rgba(0,0,0,0.1);">
                <h6 style="margin:0;color:#ddd;">Peak AQI</h6>
                <h1 style="margin:0;color:white;">{max_aqi:.0f}</h1>
                <p style="margin:0;color:#ddd;">Highest recorded</p>
            </div>
            """, unsafe_allow_html=True)
    
    with col4:
        readings_count = len(df)
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);padding:20px;border-radius:15px;color:white;box-shadow:0 4px 15px rgba(0,0,0,0.1);">
            <h6 style="margin:0;color:#ddd;">Total Readings</h6>
            <h1 style="margin:0;color:white;">{readings_count}</h1>
            <p style="margin:0;color:#ddd;">Data points collected</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col5:
        temp = df['temperature'].iloc[0] if 'temperature' in df.columns else 0
        humidity = df['humidity'].iloc[0] if 'humidity' in df.columns else 0
        st.markdown(f"""
        <div style="background:linear-gradient(135deg,#f093fb 0%,#f5576c 100%);padding:20px;border-radius:15px;color:white;box-shadow:0 4px 15px rgba(0,0,0,0.1);">
            <h6 style="margin:0;color:#ddd;">Environment</h6>
            <h1 style="margin:0;color:white;font-size:1.8rem;">{temp:.1f}°C</h1>
            <p style="margin:0;color:#ddd;">Humidity: {humidity:.1f}%</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    # ============================================================
    #  AQI TREND CHART
    # ============================================================
    
    if 'aqi' in df.columns:
        st.subheader("📈 AQI Trend")
        
        # Convert timestamp
        if 'timestamp' in df.columns:
            df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Create figure
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=df['timestamp'] if 'timestamp' in df.columns else df.index,
            y=df['aqi'],
            mode='lines+markers',
            name='AQI',
            line=dict(color='#1f77b4', width=3),
            marker=dict(size=8, color=df['aqi'], 
                       colorscale='RdYlGn_r', 
                       showscale=True,
                       colorbar=dict(title="AQI"))
        ))
        
        # Threshold lines
        fig.add_hline(y=50, line_dash="dash", line_color="#00e676", 
                      annotation_text="Good (50)", annotation_position="bottom right")
        fig.add_hline(y=100, line_dash="dash", line_color="#ffeb3b", 
                      annotation_text="Moderate (100)", annotation_position="bottom right")
        fig.add_hline(y=200, line_dash="dash", line_color="#ff9800", 
                      annotation_text="Unhealthy (200)", annotation_position="bottom right")
        fig.add_hline(y=300, line_dash="dash", line_color="#f44336", 
                      annotation_text="Hazardous (300)", annotation_position="bottom right")
        
        fig.update_layout(
            height=400,
            xaxis_title="Time",
            yaxis_title="AQI Value",
            hovermode='x unified',
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)'
        )
        
        st.plotly_chart(fig, use_container_width=True)

    # ============================================================
    #  POLLUTANT CHARTS
    # ============================================================
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🧪 Pollutant Concentrations")
        
        # Get available pollutant columns
        pollutant_cols = ['pm25', 'pm10', 'co', 'no2', 'so2', 'o3']
        available_cols = [col for col in pollutant_cols if col in df.columns]
        
        if available_cols:
            avg_pollutants = df[available_cols].mean()
            
            fig_pollutants = px.bar(
                x=avg_pollutants.index,
                y=avg_pollutants.values,
                title="Average Pollutant Levels",
                labels={'x': 'Pollutant', 'y': 'Concentration (µg/m³)'},
                color=avg_pollutants.values,
                color_continuous_scale='Blues',
                text=avg_pollutants.values
            )
            
            fig_pollutants.update_traces(texttemplate='%{text:.1f}', textposition='outside')
            fig_pollutants.update_layout(
                height=350,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)'
            )
            st.plotly_chart(fig_pollutants, use_container_width=True)
        else:
            st.info("No pollutant data available yet")
    
    with col2:
        st.subheader("📊 Category Distribution")
        
        if 'aqi_category' in df.columns:
            category_counts = df['aqi_category'].value_counts()
            
            fig_pie = px.pie(
                values=category_counts.values,
                names=category_counts.index,
                title="AQI Category Distribution",
                color=category_counts.index,
                color_discrete_map={
                    'Good': '#00e676',
                    'Moderate': '#ffeb3b',
                    'Unhealthy for Sensitive': '#ff9800',
                    'Unhealthy': '#f44336',
                    'Very Unhealthy': '#9c27b0',
                    'Hazardous': '#212121'
                }
            )
            
            fig_pie.update_layout(
                height=350,
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)'
            )
            st.plotly_chart(fig_pie, use_container_width=True)
        elif 'category' in df.columns:
            category_counts = df['category'].value_counts()
            
            fig_pie = px.pie(
                values=category_counts.values,
                names=category_counts.index,
                title="AQI Category Distribution"
            )
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.info("No category data available yet")

    # ============================================================
    #  DATA TABLE
    # ============================================================
    
    with st.expander("📋 View Raw Data", expanded=False):
        if not df.empty:
            st.dataframe(df, use_container_width=True, height=300)
            
            # Download button
            csv = df.to_csv(index=False)
            st.download_button(
                label="📥 Download Data as CSV",
                data=csv,
                file_name=f"air_quality_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )

# ============================================================
#  FOOTER
# ============================================================

st.markdown("---")
col1, col2, col3 = st.columns(3)

with col1:
    st.caption("🌍 Air Quality Monitoring System")
    st.caption("📡 ESP32 + Flask API + Streamlit")

with col2:
    if not df.empty:
        st.caption(f"📊 Total Readings: {len(df)}")
        st.caption(f"📍 Location: {selected_city if selected_city != 'All' else 'All Cities'}")

with col3:
    st.caption(f"🔄 Auto-refresh: {refresh_rate}")
    st.caption(f"📅 Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# ============================================================
#  AUTO-REFRESH
# ============================================================

if refresh_rate != "Manual" and not df.empty:
    refresh_seconds = refresh_map[refresh_rate]
    if refresh_seconds > 0:
        time.sleep(refresh_seconds)
        st.rerun()