"""
============================================================
  IMPROVED DASHBOARD - Shows All Data
============================================================
"""

import streamlit as st
import pandas as pd
import requests
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

# Page config
st.set_page_config(
    page_title="PRANA - Air Quality Dashboard",
    page_icon="🌍",
    layout="wide"
)

# API URL
API_URL = "http://172.19.105.242:5000/api"

st.title("🌍 PRANA - Predictive Real-time Air Network Analytics")
st.caption("Real-time air quality data from ESP32 sensors + Historical Data")

# Fetch data
@st.cache_data(ttl=10)
def fetch_data(limit=500):
    try:
        response = requests.get(f"{API_URL}/get_data?limit={limit}")
        if response.status_code == 200:
            data = response.json()
            if data['data']:
                df = pd.DataFrame(data['data'])
                
                # Rename columns if needed (handle both aqi and aqi_value)
                if 'aqi_value' in df.columns and 'aqi' not in df.columns:
                    df.rename(columns={'aqi_value': 'aqi'}, inplace=True)
                
                # Ensure aqi column exists
                if 'aqi' not in df.columns:
                    df['aqi'] = 0
                
                return df
        return pd.DataFrame()
    except Exception as e:
        st.error(f"Error fetching data: {e}")
        return pd.DataFrame()

@st.cache_data(ttl=10)
def fetch_summary():
    try:
        response = requests.get(f"{API_URL}/aqi_summary")
        if response.status_code == 200:
            return response.json()['data']
        return None
    except:
        return None

# Load data
df = fetch_data(limit=500)
summary = fetch_summary()

# Debug info in sidebar
with st.sidebar:
    st.subheader("📊 Data Info")
    if not df.empty:
        st.write(f"Total rows: {len(df)}")
        st.write(f"Columns: {list(df.columns)}")
        
        # Show sample data
        st.write("Sample data:")
        st.dataframe(df.head(3))

# Display KPIs
col1, col2, col3, col4, col5 = st.columns(5)

if not df.empty:
    # Check if we have valid AQI data
    if 'aqi' in df.columns:
        # Filter out AQI=0 readings (ESP32 not calibrated)
        df_filtered = df[df['aqi'] > 0]
        
        if not df_filtered.empty:
            current_aqi = df_filtered['aqi'].iloc[0]
            avg_aqi = df_filtered['aqi'].mean()
            max_aqi = df_filtered['aqi'].max()
            total = len(df_filtered)
        else:
            # Use summary data or fallback
            if summary and summary.get('average_aqi'):
                current_aqi = summary.get('average_aqi', 0)
                avg_aqi = summary.get('average_aqi', 0)
                max_aqi = summary.get('max_aqi', 0)
                total = len(df)
            else:
                current_aqi = 0
                avg_aqi = 0
                max_aqi = 0
                total = len(df)
    else:
        current_aqi = 0
        avg_aqi = 0
        max_aqi = 0
        total = len(df)
else:
    current_aqi = 0
    avg_aqi = 0
    max_aqi = 0
    total = 0

with col1:
    st.metric("Current AQI", f"{current_aqi:.0f}" if current_aqi > 0 else "No Data")

with col2:
    st.metric("Average AQI", f"{avg_aqi:.1f}" if avg_aqi > 0 else "No Data")

with col3:
    st.metric("Peak AQI", f"{max_aqi:.0f}" if max_aqi > 0 else "No Data")

with col4:
    st.metric("Total Readings", total)

with col5:
    # Show data source
    if not df.empty and len(df[df['aqi'] > 0]) > 0:
        st.metric("Data Source", "ESP32 + Kolkata")
    elif not df.empty:
        st.metric("Data Source", "Kolkata Historical")
    else:
        st.metric("Data Source", "No Data")

st.markdown("---")

# Show data info
if not df.empty:
    st.info(f"📊 Showing {len(df)} total readings.")
    
    # Show location distribution
    if 'location' in df.columns:
        locations = df['location'].value_counts()
        st.write("📍 Locations:", ", ".join([f"{k} ({v})" for k, v in locations.items()]))

# AQI Trend Chart
if not df.empty and 'aqi' in df.columns and len(df[df['aqi'] > 0]) > 0:
    st.subheader("📈 AQI Trend")
    
    df_plot = df[df['aqi'] > 0].copy()
    if 'timestamp' in df_plot.columns:
        df_plot['timestamp'] = pd.to_datetime(df_plot['timestamp'])
        df_plot = df_plot.sort_values('timestamp')
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=df_plot['timestamp'],
            y=df_plot['aqi'],
            mode='lines+markers',
            name='AQI',
            line=dict(color='#1f77b4', width=2),
            marker=dict(size=6)
        ))
        
        # Threshold lines
        fig.add_hline(y=50, line_dash="dash", line_color="#00e676", annotation_text="Good (50)")
        fig.add_hline(y=100, line_dash="dash", line_color="#ffeb3b", annotation_text="Moderate (100)")
        fig.add_hline(y=200, line_dash="dash", line_color="#ff9800", annotation_text="Unhealthy (200)")
        fig.add_hline(y=300, line_dash="dash", line_color="#f44336", annotation_text="Hazardous (300)")
        
        fig.update_layout(
            height=400,
            xaxis_title="Time",
            yaxis_title="AQI Value",
            hovermode='x unified'
        )
        
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("No timestamp data available for trend chart")
else:
    if not df.empty and 'aqi' in df.columns:
        st.warning("⚠️ No readings with AQI > 0 found. ESP32 sensors may not be calibrated yet.")
    else:
        st.warning("⚠️ No data available. Please add data to the database.")

# Category Distribution
if not df.empty and 'aqi' in df.columns and 'aqi_category' in df.columns and len(df[df['aqi'] > 0]) > 0:
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Category Distribution")
        
        category_counts = df[df['aqi'] > 0]['aqi_category'].value_counts()
        
        if not category_counts.empty:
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
            st.plotly_chart(fig_pie, use_container_width=True)
    
    with col2:
        st.subheader("🧪 Pollutant Levels")
        
        pollutant_cols = ['pm25', 'pm10', 'co', 'no2', 'so2', 'o3']
        available = [col for col in pollutant_cols if col in df.columns]
        
        if available:
            # Filter out zeros for better visualization
            df_pollutants = df[df['aqi'] > 0][available]
            avg_pollutants = df_pollutants.mean()
            
            if not avg_pollutants.empty:
                fig_bar = px.bar(
                    x=avg_pollutants.index,
                    y=avg_pollutants.values,
                    title="Average Pollutant Concentrations",
                    labels={'x': 'Pollutant', 'y': 'Concentration'},
                    color=avg_pollutants.values,
                    color_continuous_scale='Blues'
                )
                st.plotly_chart(fig_bar, use_container_width=True)
            else:
                st.info("No pollutant data available")
        else:
            st.info("No pollutant columns found in data")

# Show raw data
with st.expander("📋 View Raw Data"):
    if not df.empty:
        st.dataframe(df, use_container_width=True)
        
        # Download button
        csv = df.to_csv(index=False)
        st.download_button(
            label="📥 Download Data as CSV",
            data=csv,
            file_name=f"air_quality_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )

# Footer
st.markdown("---")
col1, col2, col3 = st.columns(3)

with col1:
    st.caption(f"🔄 Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

with col2:
    st.caption(f"📡 API: {API_URL}")

with col3:
    if not df.empty:
        st.caption(f"📊 Records: {len(df)}")

# Auto-refresh
if st.sidebar.button("🔄 Refresh Data"):
    st.cache_data.clear()
    st.rerun()