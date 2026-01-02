import streamlit as st
import folium
from streamlit_folium import st_folium
from folium.plugins import Draw

def display_map_and_get_polygon():
    """
    Displays a Folium map with drawing tools.
    Returns the geometry of the drawn polygon if available.
    """
    # Center roughly on US, but user can pan anywhere
    m = folium.Map(location=[39.8283, -98.5795], zoom_start=4)
    
    # Add Draw plugin
    draw = Draw(
        export=True,
        filename='my_data.geojson',
        position='topleft',
        draw_options={
            'polyline': False,
            'rectangle': True,
            'polygon': True,
            'circle': False,
            'marker': False,
            'circlemarker': False
        },
        edit_options={'poly': {'allowIntersection': False}}
    )
    draw.add_to(m)
    
    st.write("### 1. Select Field Location")
    st.write("Use the drawing tools (top-left of map) to draw a polygon or rectangle around your field.")
    
    # st_folium returns a dict with interaction data
    output = st_folium(m, width="100%", height=500)
    
    return output
