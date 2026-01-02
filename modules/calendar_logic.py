import pandas as pd
import datetime

def generate_calendar(start_date, crops, soil_data, climate_df):
    """
    Generates a 4-season agricultural calendar.
    """
    calendar = []
    
    # 4 Seasons from start date (Approx 3 months each)
    current_date = start_date
    if isinstance(current_date, datetime.date) and not isinstance(current_date, datetime.datetime):
         # conversion if needed, but logic uses .month which is fine
         pass
    
    seasons_labels = ["Season 1", "Season 2", "Season 3", "Season 4"]
    
    for label in seasons_labels:
        # Determine approx months
        month = current_date.month
        
        activities = []
        
        # Determine season name (Northern Hemisphere standard)
        season_name = "Unknown"
        if 3 <= month <= 5: season_name = "Spring"
        elif 6 <= month <= 8: season_name = "Summer"
        elif 9 <= month <= 11: season_name = "Fall"
        else: season_name = "Winter"
        
        # Logic Rule Engine
        if season_name == "Spring":
            activities.append("Soil Sampling")
            # Soil pH Check
            if soil_data and soil_data.get('phh2o', 7) < 6.0:
                 activities.append("Apply Lime (pH < 6.0)")
            
            # Planting
            to_plant = [c for c in crops if c in ["Corn", "Soybeans"]]
            if to_plant:
                activities.append(f"Planting: {', '.join(to_plant)}")
            
            activities.append("Base Fertilization")
            
        elif season_name == "Summer":
            activities.append("Irrigation & Monitoring")
            activities.append("Pest/Disease Scouting")
            if "Corn" in crops:
                activities.append("N-Topdressing (Corn)")
                
        elif season_name == "Fall":
            # Harvest logic
            to_harvest = [c for c in crops if c in ["Corn", "Soybeans"]]
            if to_harvest:
                activities.append(f"Harvest: {', '.join(to_harvest)}")
            
            if "Wheat" in crops:
                 activities.append("Plant Winter Wheat")
            
            activities.append("Residue Management")
                 
        elif season_name == "Winter":
            activities.append("Machinery Maintenance")
            activities.append("Crop Planning")
            if "Wheat" in crops:
                activities.append("Wheat Dormancy Monitoring")
            
        calendar.append({
            "Period": label,
            "Approx Date": current_date.strftime("%b %Y"),
            "Season": season_name,
            "Key Activities": "; ".join(activities)
        })
        
        # Advance 3 months (~90 days)
        current_date = current_date + datetime.timedelta(days=91)
        
    return pd.DataFrame(calendar)
