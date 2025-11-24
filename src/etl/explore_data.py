"""
Quick data exploration script to validate the cleaned Parquet files.
"""
import pandas as pd
from pathlib import Path

def main():
    data_dir = Path(r"c:\Users\91902\Documents\Other_Projects\Toyoto_hack_the_track\data\clean")
    
    print("=" * 80)
    print("DATA EXPLORATION")
    print("=" * 80)
    
    # Load race analysis
    print("\n[1] RACE ANALYSIS DATA")
    print("-" * 80)
    df_race = pd.read_parquet(data_dir / "race_analysis.parquet")
    print(f"Shape: {df_race.shape}")
    print(f"\nColumns ({len(df_race.columns)}):")
    print(df_race.columns.tolist())
    print(f"\nData types:")
    print(df_race.dtypes.value_counts())
    print(f"\nSample rows:")
    print(df_race[['track', 'race', 'car_number', 'lap_number', 'lap_time_sec', 
                   'sector1_sec', 'sector2_sec', 'sector3_sec', 'avg_speed_kph', 
                   'is_pit_lap', 'laps_on_tires']].head(10))
    print(f"\nPit stops by track:")
    print(df_race.groupby('track')['is_pit_lap'].sum().sort_values(ascending=False))
    
    # Load weather
    print("\n\n[2] WEATHER DATA")
    print("-" * 80)
    df_weather = pd.read_parquet(data_dir / "weather.parquet")
    print(f"Shape: {df_weather.shape}")
    print(f"\nColumns: {df_weather.columns.tolist()}")
    print(f"\nSample rows:")
    print(df_weather.head())
    print(f"\nWeather stats:")
    print(df_weather[['air_temp_c', 'humidity_pct', 'pressure_mb', 'wind_speed_kph']].describe())
    
    # Load telemetry
    print("\n\n[3] TELEMETRY SAMPLE DATA")
    print("-" * 80)
    df_telem = pd.read_parquet(data_dir / "telemetry_sample.parquet")
    print(f"Shape: {df_telem.shape}")
    print(f"\nColumns ({len(df_telem.columns)}):")
    meta_cols = ['track', 'race', 'car_number', 'lap_number']
    telem_cols = [c for c in df_telem.columns if c not in meta_cols]
    print(f"Metadata: {meta_cols}")
    print(f"Telemetry params ({len(telem_cols)}): {telem_cols[:15]}...")
    print(f"\nSample rows:")
    print(df_telem[['track', 'race', 'car_number', 'lap_number'] + telem_cols[:5]].head())
    
    # Data quality checks
    print("\n\n[4] DATA QUALITY CHECKS")
    print("-" * 80)
    print(f"Race analysis missing values:")
    missing = df_race.isnull().sum()
    print(missing[missing > 0].sort_values(ascending=False).head(10))
    
    print(f"\nLap time range: {df_race['lap_time_sec'].min():.2f}s - {df_race['lap_time_sec'].max():.2f}s")
    print(f"Avg lap time by track:")
    print(df_race.groupby('track')['lap_time_sec'].mean().sort_values())
    
    print(f"\nTracks with most laps:")
    print(df_race['track'].value_counts())
    
    print(f"\nCars per race:")
    print(df_race.groupby(['track', 'race'])['car_number'].nunique().describe())
    
    print("\n" + "=" * 80)
    print("EXPLORATION COMPLETE")
    print("=" * 80)
    print("\nData is ready for feature engineering and modeling!")

if __name__ == "__main__":
    main()
