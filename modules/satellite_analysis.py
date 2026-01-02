import ee
import streamlit as st
import datetime

def initialize_gee(project_id=None):
    """
    Attempts to initialize Google Earth Engine.
    Returns: None if successful, or error string if failed.
    """
    try:
        if project_id:
            ee.Initialize(project=project_id)
        else:
            ee.Initialize()
        return None
    except Exception as e:
        # Try to use the high-volume endpoint
        try:
            if project_id:
                ee.Initialize(opt_url='https://earthengine-highvolume.googleapis.com', project=project_id)
            else:
                ee.Initialize(opt_url='https://earthengine-highvolume.googleapis.com')
            return None
        except Exception as e2:
            return f"Init Failed: {e} | HighVol Failed: {e2}"

def get_satellite_indices(geom_coords, project_id=None):
    """
    Fetches Sentinel-2 data and calculates NDVI/NDWI.
    geom_coords: List of coordinates describing a polygon [[lon, lat], ...]
    """
    init_error = initialize_gee(project_id)
    if init_error:
        return {"error": f"GEE Error: {init_error}. Try running `earthengine authenticate` again or set your Project ID."}

    try:
        # Create EE Geometry
        roi = ee.Geometry.Polygon([geom_coords])

        # Date range: Last 30 days
        end_date = datetime.date.today()
        start_date = end_date - datetime.timedelta(days=30)

        # Sentinel-2 Harmonized (Surface Reflectance)
        # Sort by cloud cover and get the least cloudy image
        collection = ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")\
            .filterBounds(roi)\
            .filterDate(start_date.strftime("%Y-%m-%d"), end_date.strftime("%Y-%m-%d"))\
            .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 20))\
            .sort('CLOUDY_PIXEL_PERCENTAGE')

        image = collection.first()
        
        # Check if we got an image
        # We can't easily check if image is null client-side without getInfo(), which we do later.
        
        # Calculate Indices
        # NDVI = (B8 - B4) / (B8 + B4)
        ndvi = image.normalizedDifference(['B8', 'B4']).rename('NDVI')
        
        # NDWI = (B3 - B8) / (B3 + B8) (McFeeters) or (B8A-B11)/(B8A+B11) (Gao)
        # Let's use Gao for water content in plants/soil: (B8A - B11) / (B8A + B11)
        # Or Green-NIR for water bodies.
        # Requirements asked for Field Health processing. 
        # NDWI (Gao) is good for vegetation liquid water. (NIR - SWIR)
        # B8A (NIR Narrow) - B11 (SWIR)
        ndwi = image.normalizedDifference(['B8A', 'B11']).rename('NDWI')
        
        combined = image.addBands([ndvi, ndwi])
        
        # Reduce region to get mean values
        stats = combined.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=roi,
            scale=20,
            maxPixels=1e9
        )
        
        return stats.getInfo()
        
    except Exception as e:
        return {"error": str(e)}
