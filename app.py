import streamlit as st
import datetime
import pandas as pd
from shapely.geometry import shape

# Import local modules
try:
    from modules.map_interface import display_map_and_get_polygon
    from modules.data_acquisition import get_soil_data, get_climate_data
    from modules.satellite_analysis import get_satellite_indices
    from modules.economics import get_market_prices, calculate_profitability, recommend_crops
    from modules.calendar_logic import generate_calendar
except ImportError as e:
    st.error(f"Module import error: {e}. Please run from root.")
    st.stop()

# Set page config
st.set_page_config(page_title="Precision Agriculture Recommender", layout="wide", page_icon="🌾")

st.title("🌾 Precision Agriculture Recommender")
st.markdown("""
**Automated Crop Recommendation Engine**
1. **Define Field**: Draw a polygon on the map.
2. **Analyze**: System fetches Soil, Climate, and Satellite data.
3. **Recommend**: AI ranks crops (Corn, Soybeans, Wheat) based on profitability and local suitability.
""")

# Sidebar
st.sidebar.header("Configuration")
start_date = st.sidebar.date_input("Season Start Date", datetime.date.today())
# Removed Crop Selection - System now recommends from all available

# Google Cloud Project ID for Earth Engine
project_id = st.sidebar.text_input("Google Cloud Project ID (Optional)", help="Required for GEE initialization if default project not set.")
if project_id:
    st.sidebar.caption(f"Using Project ID: {project_id}")

st.divider()

# 1. Map Interface
st.subheader("1. Field Selection")
map_output = display_map_and_get_polygon()

if map_output and map_output['last_active_drawing']:
    geom = map_output['last_active_drawing']['geometry']
    
    area_ha = st.sidebar.number_input("Field Area (Hectares) [Auto-calc simplified]", value=10.0)
    
    st.success(f"Field Selected. Geometry: {geom['type']}")
    
    # Get Centroid
    coords = geom['coordinates'][0]
    lons = [p[0] for p in coords]
    lats = [p[1] for p in coords]
    center_lon = sum(lons) / len(lons)
    center_lat = sum(lats) / len(lats)
    
    if st.button("Analyze & Recommend", type="primary"):
        progress_bar = st.progress(0)
        
        # 2. Data Acquisition
        st.write("---")
        st.subheader("2. Site Analysis")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.info("Fetching Soil Data (ISRIC)...")
            soil_data = get_soil_data(center_lat, center_lon)
            if soil_data:
                st.write("**Soil Properties:**")
                st.json(soil_data)
            else:
                st.error("Soil data unavailable.")
        progress_bar.progress(30)
                
        with col2:
            st.info("Fetching Climate Data (NASA)...")
            climate_df = get_climate_data(center_lat, center_lon)
            if climate_df is not None:
                st.write(f"**Climate Data:** Retrieved {len(climate_df)} days.")
                st.line_chart(climate_df['T2M'].tail(30)) 
            else:
                st.error("Climate data unavailable.")
        progress_bar.progress(60)
        
        with col3:
            st.info("Fetching Satellite Data (GEE)...")
            sat_indices = get_satellite_indices(geom['coordinates'][0], project_id=project_id)
            if sat_indices:
                st.write("**Vegetation Indices (Last 30 Days):**")
                st.write(sat_indices)
                if "NDVI" in sat_indices and isinstance(sat_indices["NDVI"], (int, float)):
                    st.metric("Mean NDVI", f"{sat_indices['NDVI']:.2f}")
            else:
                st.error("Satellite analysis failed.")
        progress_bar.progress(80)
                
        # 3. Recommendations
        st.write("---")
        st.subheader("3. Crop Recommendations")
        
        prices = get_market_prices()
        profit_df = calculate_profitability(area_ha, prices)
        
        # Run Recommendation Logic
        ranked_df = recommend_crops(profit_df, soil_data)
        
        # Display Winner
        if not ranked_df.empty:
            winner = ranked_df.iloc[0]
            st.markdown(f"### 🏆 Top Recommendation: **{winner['Crop']}**")
            st.caption(f"Based on Net Profit (${winner['Net Profit ($)']}) and Soil Suitability.")
            
            # Comparison Table
            st.write("**Comparative Analysis:**")
            st.dataframe(ranked_df[['Rank', 'Crop', 'Net Profit ($)', 'Total Score', 'Price Assumed ($/bu)', 'Expected Yield (bu/ha)']])
            
            # Generate Calendar for Winner
            st.write("---")
            st.subheader(f"4. Season Plan for {winner['Crop']}")
            calendar_df = generate_calendar(start_date, [winner['Crop']], soil_data, climate_df)
            st.table(calendar_df)
        else:
            st.error("Could not generate recommendations.")
            
        progress_bar.progress(100)
        st.success("Analysis Complete!")

else:
    st.info("Please draw a polygon on the map to start.")
