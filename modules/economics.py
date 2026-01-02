import yfinance as yf
import pandas as pd

def get_market_prices():
    """
    Fetches futures prices for Corn, Soybeans, Wheat.
    Returns a dict of prices in USD.
    Note: ZC=F (Corn) is in cents/bushel.
    """
    tickers = {
        "Corn": "ZC=F",
        "Soybeans": "ZS=F",
        "Wheat": "ZW=F"
    }
    
    prices = {}
    for crop, ticker in tickers.items():
        try:
            t = yf.Ticker(ticker)
            # Get last closing price
            hist = t.history(period="1d")
            if not hist.empty:
                val = hist['Close'].iloc[-1]
                # Convert cents to dollars for Corn/Wheat/Soybeans if they are in cents
                # CBOT Agricultural futures are usually cents per bushel.
                prices[crop] = val / 100.0
            else:
                prices[crop] = 0.0 # Fallback
        except Exception:
            prices[crop] = 0.0
            
    return prices

def calculate_profitability(area_hectares, prices):
    """
    Calculates estimated profit based on typical yields and input costs.
    Area: Hectares
    Prices: $/bushel
    """
    # Assumptions (per hectare)
    # Yields (bushels/ha) roughly: Corn ~160-200 bu/acre -> ~400-500 bu/ha?
    # 1 hectare = 2.47 acres.
    # Corn Yield: 170 bu/acre * 2.47 = ~420 bu/ha
    # Soy Yield: 50 bu/acre * 2.47 = ~123 bu/ha
    # Wheat Yield: 70 bu/acre * 2.47 = ~170 bu/ha
    
    # Input Costs ($/ha) (Seed, Fert, Chem, Fuel) - Rough Global Estimates
    
    assumptions = {
        "Corn": {"yield_bu_ha": 420, "cost_ha": 1200, "optimal_ph_min": 5.8, "optimal_ph_max": 7.0},
        "Soybeans": {"yield_bu_ha": 125, "cost_ha": 700, "optimal_ph_min": 6.0, "optimal_ph_max": 7.0},
        "Wheat": {"yield_bu_ha": 170, "cost_ha": 800, "optimal_ph_min": 6.0, "optimal_ph_max": 7.5}
    }
    
    results = []
    # Force calculation for all tracked crops
    target_crops = ["Corn", "Soybeans", "Wheat"]
    
    for crop in target_crops:
        data = assumptions[crop]
        price_per_bu = prices.get(crop, 0)
        
        if price_per_bu == 0:
            # Fallback prices if API fails: Corn $4.50, Soy $12, Wheat $6
            defaults = {"Corn": 4.5, "Soybeans": 12.0, "Wheat": 6.0}
            price_per_bu = defaults.get(crop, 0)

        revenue = data['yield_bu_ha'] * price_per_bu * area_hectares
        cost = data['cost_ha'] * area_hectares
        profit = revenue - cost
        
        results.append({
            "Crop": crop,
            "Price Assumed ($/bu)": round(price_per_bu, 2),
            "Expected Yield (bu/ha)": data['yield_bu_ha'],
            "Total Revenue ($)": round(revenue, 2),
            "Total Cost ($)": round(cost, 2),
            "Net Profit ($)": round(profit, 2)
        })
        
    return pd.DataFrame(results)

def recommend_crops(profit_df, soil_data):
    """
    Ranks crops based on Net Profit and Soil Suitability.
    soil_data: dict with 'phh2o', etc.
    Returns: DataFrame with 'Score' and 'Rank'.
    """
    # Create a copy to avoid SettingWithCopy warning
    df = profit_df.copy()
    
    # 1. Normalize Profit Score (0-100)
    max_profit = df['Net Profit ($)'].max()
    if max_profit > 0:
        df['Profit Score'] = (df['Net Profit ($)'] / max_profit) * 80 # Profit is 80% of weight
    else:
        df['Profit Score'] = 0
        
    # 2. Soil Suitability Score (20% weight)
    # Simple Mock Logic: Check pH
    # Corn likes 5.8-7.0
    # Soy likes 6.0-7.0
    # Wheat likes 6.0-7.5
    
    soil_ph = soil_data.get('phh2o', 6.5) if soil_data else 6.5
    
    def get_soil_score(crop):
        if crop == "Corn":
            if 5.8 <= soil_ph <= 7.0: return 20
            elif 5.5 <= soil_ph <= 7.5: return 10
            else: return 0
        elif crop == "Soybeans":
            if 6.0 <= soil_ph <= 7.0: return 20
            elif 5.5 <= soil_ph <= 7.5: return 10
            else: return 0
        elif crop == "Wheat":
            if 6.0 <= soil_ph <= 7.5: return 20
            elif 5.5 <= soil_ph <= 8.0: return 10
            else: return 0
        return 10
    
    df['Soil Score'] = df['Crop'].apply(get_soil_score)
    
    # Total Score
    df['Total Score'] = df['Profit Score'] + df['Soil Score']
    
    # Rank
    df = df.sort_values(by='Total Score', ascending=False).reset_index(drop=True)
    df['Rank'] = df.index + 1
    
    return df
