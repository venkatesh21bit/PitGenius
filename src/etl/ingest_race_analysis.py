"""
Ingest and clean race analysis data (23_AnalysisEnduranceWithSections files).
"""
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Dict
import re


def parse_lap_time_to_seconds(time_str: str) -> float:
    """
    Convert lap time from MM:SS.mmm format to total seconds.
    
    Args:
        time_str: Time string in format like "1:39.725"
        
    Returns:
        Total seconds as float, or NaN if invalid
    """
    if pd.isna(time_str) or time_str == "" or time_str == "0":
        return np.nan
    
    try:
        # Handle MM:SS.mmm format
        if ":" in str(time_str):
            parts = str(time_str).split(":")
            minutes = int(parts[0])
            seconds = float(parts[1])
            return minutes * 60 + seconds
        else:
            # Already in seconds
            return float(time_str)
    except (ValueError, IndexError):
        return np.nan


def clean_analysis_dataframe(df: pd.DataFrame, track: str, race: str) -> pd.DataFrame:
    """
    Clean and standardize a race analysis dataframe.
    
    Args:
        df: Raw dataframe from CSV
        track: Track name
        race: Race identifier (R1 or R2)
        
    Returns:
        Cleaned dataframe
    """
    # Make a copy
    df = df.copy()
    
    # Add metadata columns
    df["track"] = track
    df["race"] = race
    
    # Standardize column names (handle inconsistencies)
    column_mapping = {
        "NUMBER": "car_number",
        "DRIVER_NUMBER": "driver_number",
        "LAP_NUMBER": "lap_number",
        "LAP_TIME": "lap_time_str",
        "LAP_IMPROVEMENT": "lap_improvement",
        "CROSSING_FINISH_LINE_IN_PIT": "crossing_fl_in_pit",
        "S1": "sector1_str",
        "S2": "sector2_str",
        "S3": "sector3_str",
        "S1_IMPROVEMENT": "s1_improvement",
        "S2_IMPROVEMENT": "s2_improvement",
        "S3_IMPROVEMENT": "s3_improvement",
        "KPH": "avg_speed_kph",
        "ELAPSED": "elapsed_str",
        "HOUR": "hour",
        "TOP_SPEED": "top_speed_kph",
        "PIT_TIME": "pit_time_str",
        "CLASS": "class",
        "MANUFACTURER": "manufacturer",
        "FLAG_AT_FL": "flag_at_fl",
        "DRIVER_NAME": "driver_name",
        "TEAM": "team",
        "GROUP": "group"
    }
    
    # Strip whitespace from all column names first
    df.columns = df.columns.str.strip()
    
    # Rename columns that exist
    for old_col, new_col in column_mapping.items():
        if old_col in df.columns:
            df.rename(columns={old_col: new_col}, inplace=True)
    
    # Parse time columns to seconds
    time_cols = ["lap_time_str", "sector1_str", "sector2_str", "sector3_str", 
                 "elapsed_str", "pit_time_str"]
    
    for col in time_cols:
        if col in df.columns:
            new_col = col.replace("_str", "_sec")
            df[new_col] = df[col].apply(parse_lap_time_to_seconds)
            # Drop original string column to save space
            df.drop(columns=[col], inplace=True)
    
    # Convert numeric columns
    numeric_cols = ["car_number", "driver_number", "lap_number", "avg_speed_kph", 
                    "top_speed_kph", "lap_improvement", "s1_improvement", 
                    "s2_improvement", "s3_improvement"]
    
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    
    # Create derived columns
    if "pit_time_sec" in df.columns:
        df["is_pit_lap"] = df["pit_time_sec"].notna() & (df["pit_time_sec"] > 0)
    else:
        # Detect pit laps from abnormally long lap times
        if "lap_time_sec" in df.columns:
            median_lap = df["lap_time_sec"].median()
            df["is_pit_lap"] = df["lap_time_sec"] > (median_lap * 1.5)
    
    # Sort by lap number
    if "lap_number" in df.columns:
        df = df.sort_values(["car_number", "lap_number"]).reset_index(drop=True)
    
    # Drop remaining string/object columns that contain time data (IM columns, etc.)
    # These are intermediate markers we don't need for analysis
    cols_to_drop = [col for col in df.columns if col.endswith("_time") or col.endswith("_elapsed") or 
                    col.startswith("IM") or col.startswith("FL_") or col.startswith("S1_") or 
                    col.startswith("S2_") or col.startswith("S3_") or col == "hour"]
    cols_to_drop = [col for col in cols_to_drop if col in df.columns and df[col].dtype == 'object']
    if cols_to_drop:
        df.drop(columns=cols_to_drop, inplace=True)
    
    return df


def load_all_analysis_files(file_paths: List[Path]) -> pd.DataFrame:
    """
    Load and combine all race analysis files.
    
    Args:
        file_paths: List of paths to analysis CSV files
        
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
            df_clean = clean_analysis_dataframe(df, track, race)
            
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


def compute_stint_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute stint-based features (laps since pit, tire age, etc.).
    
    Args:
        df: Race analysis dataframe
        
    Returns:
        Dataframe with additional stint features
    """
    df = df.copy()
    
    # Group by track, race, and car
    df = df.sort_values(["track", "race", "car_number", "lap_number"])
    
    # Calculate stint number and laps on tires
    df["stint_id"] = (
        df.groupby(["track", "race", "car_number"])["is_pit_lap"]
        .cumsum()
    )
    
    df["laps_on_tires"] = (
        df.groupby(["track", "race", "car_number", "stint_id"])
        .cumcount() + 1
    )
    
    # Calculate lap time degradation within stint
    df["best_lap_in_stint"] = (
        df.groupby(["track", "race", "car_number", "stint_id"])["lap_time_sec"]
        .transform("min")
    )
    
    if "lap_time_sec" in df.columns:
        df["lap_time_delta_from_best"] = df["lap_time_sec"] - df["best_lap_in_stint"]
    
    return df


if __name__ == "__main__":
    from data_discovery import discover_dataset_files
    
    # Discover files
    dataset_dir = r"c:\Users\91902\Documents\Other_Projects\Toyoto_hack_the_track\dataset"
    files = discover_dataset_files(dataset_dir)
    
    # Load analysis files
    print("\n" + "=" * 80)
    print("LOADING RACE ANALYSIS FILES")
    print("=" * 80 + "\n")
    
    df_analysis = load_all_analysis_files(files["analysis"])
    
    # Compute stint features
    print("\nComputing stint features...")
    df_analysis = compute_stint_features(df_analysis)
    
    # Save to parquet
    output_path = Path(dataset_dir).parent / "data" / "clean" / "race_analysis.parquet"
    df_analysis.to_parquet(output_path, index=False, compression="snappy")
    
    print(f"\n✓ Saved to: {output_path}")
    print(f"  Rows: {len(df_analysis):,}")
    print(f"  Columns: {len(df_analysis.columns)}")
    print(f"  Size: {output_path.stat().st_size / (1024*1024):.2f} MB")
    
    # Print summary
    print("\nSummary:")
    print(f"  Tracks: {df_analysis['track'].nunique()}")
    print(f"  Races: {len(df_analysis.groupby(['track', 'race']))}")
    print(f"  Cars: {df_analysis['car_number'].nunique()}")
    print(f"  Total laps: {len(df_analysis):,}")
    print(f"  Pit stops: {df_analysis['is_pit_lap'].sum():,}")
