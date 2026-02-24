import pandas as pd
import requests
from datetime import datetime

# --- CONFIGURATION ---
INPUT_CSV = "gt_rec_data copy.csv"
OUTPUT_CSV = "gt_rec_enriched.csv"

# Georgia Tech CRC Coordinates
LATITUDE = 33.7756
LONGITUDE = -84.3963

def get_weather_description(code):
    """Maps standard WMO weather codes to human-readable conditions."""
    if code == 0: return "Clear"
    elif 1 <= code <= 3: return "Cloudy"
    elif 45 <= code <= 48: return "Fog"
    elif 51 <= code <= 69: return "Rain"
    elif 71 <= code <= 79: return "Snow"
    elif 80 <= code <= 99: return "Showers/Storms"
    else: return "Unknown"

def enrich_dataset():
    print("Starting ETL Process: Extracting, Transforming, and Loading...")

    # 1. EXTRACT: Load your existing gym data
    df_gym = pd.read_csv(INPUT_CSV)
    df_gym['Timestamp'] = pd.to_datetime(df_gym['Timestamp'])
    df_gym = df_gym.sort_values('Timestamp') # Ensure it's in chronological order
    
    # Clean the Occupancy column (Turn "Busy - 50%" into just 50)
    print("Transforming: Cleaning occupancy percentages...")
    df_gym['Occupancy_Pct'] = df_gym['Occupancy'].str.extract(r'(\d+)').astype(float)

    # 2. EXTRACT WEATHER: Find our date range to pull the exact weather needed
    start_date = df_gym['Timestamp'].min().strftime('%Y-%m-%d')
    end_date = df_gym['Timestamp'].max().strftime('%Y-%m-%d')
    
    print(f"Transforming: Fetching historical weather from {start_date} to {end_date}...")
    
    # Open-Meteo Historical API URL (Configured for Atlanta/New_York timezone)
    url = (f"https://archive-api.open-meteo.com/v1/archive?"
           f"latitude={LATITUDE}&longitude={LONGITUDE}&"
           f"start_date={start_date}&end_date={end_date}&"
           f"hourly=temperature_2m,weather_code&"
           f"temperature_unit=fahrenheit&timezone=America%2FNew_York")
    
    response = requests.get(url).json()
    
    # Build a DataFrame out of the weather API response
    weather_data = {
        "Timestamp": pd.to_datetime(response["hourly"]["time"]),
        "Temperature_F": response["hourly"]["temperature_2m"],
        "Condition_Code": response["hourly"]["weather_code"]
    }
    df_weather = pd.DataFrame(weather_data)
    
    # Convert the numerical codes to text (e.g., 0 -> "Clear")
    df_weather["Weather_Condition"] = df_weather["Condition_Code"].apply(get_weather_description)
    df_weather = df_weather.drop(columns=["Condition_Code"])

    # 3. TRANSFORM (MERGE): Join the Gym data and Weather data based on closest time
    print("Transforming: Merging datasets by Timestamp...")
    # merge_asof matches each gym 15-min snapshot to the nearest hourly weather reading
    df_final = pd.merge_asof(
        df_gym, 
        df_weather, 
        on="Timestamp", 
        direction="nearest"
    )

    # Reorder columns to look clean
    df_final = df_final[['Timestamp', 'Day', 'Occupancy', 'Occupancy_Pct', 'Temperature_F', 'Weather_Condition']]

    # 4. LOAD: Save the finalized, clean dataset
    df_final.to_csv(OUTPUT_CSV, index=False)
    print(f"\nSUCCESS! Enriched data saved to {OUTPUT_CSV}")
    print(f"Total Rows Processed: {len(df_final)}")
    
if __name__ == "__main__":
    enrich_dataset()