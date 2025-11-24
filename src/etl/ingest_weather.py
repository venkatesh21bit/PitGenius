"""
Ingest and clean weather data (26_Weather files).
"""
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List
from datetime import datetime


def clean_weather_dataframe(df: pd.DataFrame, track: str, race: str) -> pd.DataFrame:
    """
    Clean and standardize a weather dataframe.
    
    Args:
        df: Raw dataframe from CSV
        track: Track name
        race: Race identifier (R1 or R2)
        
    Returns:
        Cleaned dataframe
    """
    df = df.copy()
    
    # Add metadata
    df["track"] = track
    df["race"] = race
    
    # Strip whitespace from column names
    df.columns = df.columns.str.strip()
    
    # Standardize column names
    column_mapping = {
        "TIME_UTC_SECONDS": "time_utc_seconds",
        "TIME_UTC_STR": "time_utc_str",
        "AIR_TEMP": "air_temp_c",
        "TRACK_TEMP": "track_temp_c",
        "HUMIDITY": "humidity_pct",
        "PRESSURE": "pressure_mb",
        "WIND_SPEED": "wind_speed_kph",
        "WIND_DIRECTION": "wind_direction_deg",
        "RAIN": "rain"
    }
    
    for old_col, new_col in column_mapping.items():
        if old_col in df.columns:
            df.rename(columns={old_col: new_col}, inplace=True)
    
    # Convert numeric columns
    numeric_cols = ["time_utc_seconds", "air_temp_c", "track_temp_c", "humidity_pct",
                    "pressure_mb", "wind_speed_kph", "wind_direction_deg", "rain"]
    
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    
    # Handle track_temp = 0 (likely sensor issue)
    if "track_temp_c" in df.columns:
        df.loc[df["track_temp_c"] == 0, "track_temp_c"] = np.nan
    
    # Parse timestamp
    if "time_utc_str" in df.columns:
        try:
            df["timestamp"] = pd.to_datetime(df["time_utc_str"], format="mixed", errors="coerce")
        except:
            df["timestamp"] = pd.to_datetime(df["time_utc_str"], errors="coerce")
    elif "time_utc_seconds" in df.columns:
        df["timestamp"] = pd.to_datetime(df["time_utc_seconds"], unit="s", errors="coerce")
    
    # Sort by timestamp
    if "timestamp" in df.columns:
        df = df.sort_values("timestamp").reset_index(drop=True)
    
    return df


def load_all_weather_files(file_paths: List[Path]) -> pd.DataFrame:
    """
    Load and combine all weather files.
    
    Args:
        file_paths: List of paths to weather CSV files
        
    Returns:
        Combined dataframe
    """
    from .data_discovery import extract_metadata_from_path
    
    all_dfs = []
    
    for file_path in file_paths:
        print(f"Loading: {file_path.name}")
        
        # Extract metadata
        meta = extract_metadata_from_path(file_path)
        track = meta["track"]
        race = meta["race"]
        
        try:
            # Read CSV (try both comma and semicolon delimiters)
            df = pd.read_csv(file_path, encoding="utf-8-sig", sep=None, engine="python")
            
            # Clean and standardize
            df_clean = clean_weather_dataframe(df, track, race)
            
            all_dfs.append(df_clean)
            print(f"  [OK] Loaded {len(df_clean)} rows from {track} {race}")
            
        except Exception as e:
            print(f"  [ERROR] Error loading {file_path}: {e}")
            continue
    
    # Combine all dataframes
    if all_dfs:
        combined = pd.concat(all_dfs, ignore_index=True)
        print(f"\n[OK] Combined {len(all_dfs)} files into {len(combined)} total rows")
        return combined
    else:
        return pd.DataFrame()


def aggregate_weather_by_time_window(df: pd.DataFrame, window_minutes: int = 2) -> pd.DataFrame:
    """
    Aggregate weather data into time windows (for joining with lap data).
    
    Args:
        df: Weather dataframe
        window_minutes: Time window in minutes
        
    Returns:
        Aggregated dataframe
    """
    if "timestamp" not in df.columns:
        return df
    
    df = df.copy()
    
    # Group by track, race, and time window
    df["time_window"] = df["timestamp"].dt.floor(f"{window_minutes}min")
    
    # Aggregate numeric columns
    agg_dict = {
        "air_temp_c": "mean",
        "track_temp_c": "mean",
        "humidity_pct": "mean",
        "pressure_mb": "mean",
        "wind_speed_kph": "mean",
        "wind_direction_deg": "mean",
        "rain": "max"  # Any rain in window
    }
    
    # Filter to existing columns
    agg_dict = {k: v for k, v in agg_dict.items() if k in df.columns}
    
    df_agg = (
        df.groupby(["track", "race", "time_window"])
        .agg(agg_dict)
        .reset_index()
    )
    
    return df_agg


if __name__ == "__main__":
    from data_discovery import discover_dataset_files
    
    # Discover files
    dataset_dir = r"c:\Users\91902\Documents\Other_Projects\Toyoto_hack_the_track\dataset"
    files = discover_dataset_files(dataset_dir)
    
    # Load weather files
    print("\n" + "=" * 80)
    print("LOADING WEATHER FILES")
    print("=" * 80 + "\n")
    
    df_weather = load_all_weather_files(files["weather"])
    
    # Save raw weather data
    output_path_raw = Path(dataset_dir).parent / "data" / "clean" / "weather_raw.parquet"
    df_weather.to_parquet(output_path_raw, index=False, compression="snappy")
    
    print(f"\n✓ Saved raw weather to: {output_path_raw}")
    print(f"  Rows: {len(df_weather):,}")
    print(f"  Size: {output_path_raw.stat().st_size / (1024):.2f} KB")
    
    # Aggregate by time window
    print("\nAggregating weather by 2-minute windows...")
    df_weather_agg = aggregate_weather_by_time_window(df_weather, window_minutes=2)
    
    # Save aggregated weather data
    output_path_agg = Path(dataset_dir).parent / "data" / "clean" / "weather.parquet"
    df_weather_agg.to_parquet(output_path_agg, index=False, compression="snappy")
    
    print(f"\n✓ Saved aggregated weather to: {output_path_agg}")
    print(f"  Rows: {len(df_weather_agg):,}")
    print(f"  Size: {output_path_agg.stat().st_size / (1024):.2f} KB")
    
    # Print summary
    print("\nSummary:")
    print(f"  Tracks: {df_weather['track'].nunique()}")
    print(f"  Races: {len(df_weather.groupby(['track', 'race']))}")
    print(f"  Time range: {df_weather['timestamp'].min()} to {df_weather['timestamp'].max()}")
    print(f"  Avg air temp: {df_weather['air_temp_c'].mean():.1f}°C")
    print(f"  Rain events: {df_weather['rain'].sum()}")
