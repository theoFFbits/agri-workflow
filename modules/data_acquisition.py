import requests
import pandas as pd
import datetime
import streamlit as st

def get_soil_data(lat, lon):
    """
    Fetches soil data from ISRIC SoilGrids API.
    Returns a dictionary of soil properties (pH, Clay, Sand, Organic Carbon).
    """
    url = "https://rest.isric.org/soilgrids/v2.0/properties/query"
    
    # properties:
    # phh2o: Soil pH
    # clay: Clay content
    # sand: Sand content
    # ocd: Organic Carbon Density
    properties = ["clay", "sand", "phh2o", "ocd"]
    depths = ["0-5cm", "5-15cm"]
    
    params = {
        "lon": lon,
        "lat": lat,
        "property": properties,
        "depth": depths,
        "value": "mean"
    }
    
    try:
        response = requests.get(url, params=params)
        if response.status_code != 200:
            st.warning(f"ISRIC API Error: {response.status_code}")
            return None
            
        data = response.json()
        
        soil_info = {}
        if 'properties' in data and 'layers' in data['properties']:
            for layer in data['properties']['layers']:
                name = layer['name']
                # Average across fetched depths
                values = []
                for d in layer['depths']:
                     if 'mean' in d['values']:
                         values.append(d['values']['mean'])
                
                if values:
                    avg_val = sum(values) / len(values)
                    
                    # Unit conversions based on SoilGrids docs:
                    # phh2o: pH * 10 -> divide by 10
                    # clay/sand: g/kg (0-1000)
                    # ocd: hg/m3 (decigram per cubic meter) -> divide by 10 to get kg/m3 ? No, let's keep raw but note unit.
                    
                    if name == 'phh2o':
                        avg_val /= 10.0
                    
                    soil_info[name] = avg_val
            return soil_info
        return None
    except Exception as e:
        st.error(f"Error fetching soil data: {e}")
        return None

def get_climate_data(lat, lon):
    """
    Fetches last 365 days of climate data from NASA POWER API.
    Returns a DataFrame.
    """
    base_url = "https://power.larc.nasa.gov/api/temporal/daily/point"
    
    end_date = datetime.date.today()
    start_date = end_date - datetime.timedelta(days=365)
    
    params = {
        "parameters": "T2M,PRECTOTCORR", # Temp at 2m, Precipitation
        "community": "AG",
        "longitude": lon,
        "latitude": lat,
        "start": start_date.strftime("%Y%m%d"),
        "end": end_date.strftime("%Y%m%d"),
        "format": "JSON"
    }
    
    try:
        response = requests.get(base_url, params=params)
        if response.status_code != 200:
            st.warning(f"NASA POWER API Error: {response.status_code}")
            return None
            
        data = response.json()
        
        if 'properties' in data and 'parameter' in data['properties']:
            # Create DF from the parameter dictionary
            # structure: {'T2M': {'20230101': 12.5, ...}, 'PRECTOTCORR': ...}
            params_data = data['properties']['parameter']
            df = pd.DataFrame(params_data)
            df.index = pd.to_datetime(df.index, format='%Y%m%d')
            df.index.name = 'Date'
            return df
        return None
    except Exception as e:
        st.error(f"Error fetching climate data: {e}")
        return None
