"""
============================================================
  PRANA DASHBOARD - SHOW ALL DATA
  Displays data from ALL locations
============================================================
"""

import streamlit as st
import pandas as pd
import requests
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

st.set_page_config(
    page_title="PRANA - All Data Dashboard",
    page_icon="🌍",
    layout="wide"
)

API_URL = "http://172.19.105.242:5000/api"

st.title("🌍 PRANA - All Locations Dashboard")
st.caption("Showing data from ALL locations (Mumbai + Kolkata + Others)")

@st.cache_data(ttl=10)
def fetch_all_data():
    """Fetch ALL data from API"""
    try:
        # Get ALL data (no limit)
        response = requests.get(f"{API_URL}/get_data?limit=5000", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data['data']:
                df = pd.DataFrame(data['data'])
                if 'aqi_value' in df.columns and 'aqi' not in df.columns:
                    df.rename(columns={'aqi_value': 'aqi'}, inplace=True)
                if 'aqi' not in df.columns:
                    df['aqi'] = 0
                return df
        return pd.DataFrame()
    except Exception as e:
        st.error(f"Error: {e}")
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
df = fetch_all_data()
summary = fetch_summary()

# Sidebar
with st.sidebar:
    st.subheader("📊 Data Info")
    if not df.empty:
        st.write(f"Total rows: {len(df)}")
        st.write(f"Columns: {list(df.columns)}")
        
        # Show locations
        if 'location' in df.columns:
            locations = df['location'].value_counts()
            st.write("📍 Locations:")
            for loc, count in locations.items():
                st.write(f"  {loc}: {count} readings")
    
    st.markdown("---")
    if st.button("🔄 Refresh Data"):
        st.cache_data.clear()
        st.rerun()

# KPIs
col1, col2, col3, col4, col5 = st.columns(5)

if not df.empty and 'aqi' in df.columns:
    # Filter valid AQI
    df_valid = df[df['aqi'] > 0]
    
    if not df_valid.empty:
        current_aqi = df_valid.iloc[0]['aqi']
        avg_aqi = df_valid['aqi'].mean()
        max_aqi = df_valid['aqi'].max()
        total_valid = len(df_valid)
        
        # Count locations
        if 'location' in df.columns:
            location_count = df['location'].nunique()
            locations = df['location'].value_counts()
            loc_str = ", ".join([f"{k} ({v})" for k, v in locations.items() if v > 0][:3])
            if len(locations) > 3:
                loc_str += f" + {len(locations)-3} more"
        else:
            loc_str = "Unknown"
    else:
        current_aqi = 0
        avg_aqi = 0
        max_aqi = 0
        total_valid = 0
        loc_str = "No Data"
else:
    current_aqi = 0
    avg_aqi = 0
    max_aqi = 0
    total_valid = 0
    loc_str = "No Data"

with col1:
    st.metric("Current AQI", f"{current_aqi:.0f}" if current_aqi > 0 else "No Data")

with col2:
    st.metric("Average AQI", f"{avg_aqi:.1f}" if avg_aqi > 0 else "No Data")

with col3:
    st.metric("Peak AQI", f"{max_aqi:.0f}" if max_aqi > 0 else "No Data")

with col4:
    st.metric("Total Readings", len(df))

with col5:
    st.metric("Locations", loc_str)

st.markdown("---")

# Location Distribution
if not df.empty and 'location' in df.columns:
    st.subheader("📍 Location Distribution")
    
    locations = df['location'].value_counts()
    
    fig_loc = px.bar(
        x=locations.index,
        y=locations.values,
        title="Readings per Location",
        labels={'x': 'Location', 'y': 'Number of Readings'},
        color=locations.values,
        color_continuous_scale='Viridis'
    )
    st.plotly_chart(fig_loc, use_container_width=True)

# AQI Trend by Location
if not df.empty and 'aqi' in df.columns and 'location' in df.columns:
    st.subheader("📈 AQI Trend by Location")
    
    df_plot = df[df['aqi'] > 0].copy()
    if 'timestamp' in df_plot.columns:
        df_plot['timestamp'] = pd.to_datetime(df_plot['timestamp'])
        df_plot = df_plot.sort_values('timestamp')
        
        fig = go.Figure()
        
        # Add trace for each location
        for location in df_plot['location'].unique():
            loc_data = df_plot[df_plot['location'] == location]
            fig.add_trace(go.Scatter(
                x=loc_data['timestamp'],
                y=loc_data['aqi'],
                mode='lines+markers',
                name=location,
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
            hovermode='x unified',
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        
        st.plotly_chart(fig, use_container_width=True)

# Category Distribution
if not df.empty and 'aqi_category' in df.columns and 'location' in df.columns:
    st.subheader("📊 Category Distribution by Location")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Overall distribution
        category_counts = df[df['aqi'] > 0]['aqi_category'].value_counts()
        
        fig_pie = px.pie(
            values=category_counts.values,
            names=category_counts.index,
            title="Overall AQI Category Distribution",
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
        # Distribution by location
        category_by_loc = pd.crosstab(df[df['aqi'] > 0]['location'], df[df['aqi'] > 0]['aqi_category'])
        
        fig_heat = px.imshow(
            category_by_loc,
            title="Category Distribution by Location",
            labels=dict(x="Category", y="Location", color="Count"),
            color_continuous_scale='Blues',
            aspect="auto"
        )
        st.plotly_chart(fig_heat, use_container_width=True)

# Show raw data
with st.expander("📋 View Raw Data"):
    if not df.empty:
        st.dataframe(df, use_container_width=True)
        
        # Download button
        csv = df.to_csv(index=False)
        st.download_button(
            label="📥 Download Data as CSV",
            data=csv,
            file_name=f"air_quality_all_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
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
        st.caption(f"📊 Total Records: {len(df)}")