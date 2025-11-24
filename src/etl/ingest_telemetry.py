"""
Sample and process telemetry data (large files with long-format telemetry_name/value).
"""
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Dict, Optional
import warnings


def sample_telemetry_file(
    file_path: Path, 
    sample_rate: float = 0.1,
    telemetry_params: Optional[List[str]] = None
) -> pd.DataFrame:
    """
    Sample a large telemetry file and pivot to wide format.
    
    Args:
        file_path: Path to telemetry CSV
        sample_rate: Fraction of rows to sample (0.1 = 10%)
        telemetry_params: List of telemetry parameters to keep (None = all)
        
    Returns:
        Sampled and pivoted dataframe
    """
    print(f"  Sampling {file_path.name} at {sample_rate*100:.0f}% rate...")
    
    # Read with sampling
    try:
        # Try to estimate total rows
        with open(file_path, 'r') as f:
            # Count lines (first pass)
            total_lines = sum(1 for _ in f)
        
        # Calculate skiprows
        skip_interval = int(1 / sample_rate)
        skiprows = lambda i: i > 0 and i % skip_interval != 0
        
        df = pd.read_csv(file_path, skiprows=skiprows, encoding="utf-8-sig")
        print(f"    Sampled {len(df):,} rows from ~{total_lines:,} total")
        
    except Exception as e:
        print(f"    Warning: Could not sample efficiently, reading all rows: {e}")
        df = pd.read_csv(file_path, encoding="utf-8-sig")
        # Random sample
        if len(df) > 10000:
            df = df.sample(frac=sample_rate, random_state=42)
            print(f"    Random sampled to {len(df):,} rows")
    
    return df


def pivot_telemetry_to_wide(df: pd.DataFrame, track: str, race: str) -> pd.DataFrame:
    """
    Pivot telemetry from long format (telemetry_name/value) to wide format.
    
    Args:
        df: Long-format telemetry dataframe
        track: Track name
        race: Race identifier
        
    Returns:
        Wide-format dataframe with telemetry parameters as columns
    """
    df = df.copy()
    
    # Add metadata
    df["track"] = track
    df["race"] = race
    
    # Standardize column names
    column_mapping = {
        "vehicle_id": "vehicle_id",
        "vehicle_number": "car_number",
        "lap": "lap_number",
        "timestamp": "timestamp",
        "telemetry_name": "param_name",
        "telemetry_value": "param_value",
        "outing": "outing"
    }
    
    for old_col, new_col in column_mapping.items():
        if old_col in df.columns:
            df.rename(columns={old_col: new_col}, inplace=True)
    
    # Convert timestamp
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    
    # Convert param_value to numeric
    if "param_value" in df.columns:
        df["param_value"] = pd.to_numeric(df["param_value"], errors="coerce")
    
    # Pivot to wide format
    if "param_name" in df.columns and "param_value" in df.columns:
        # Group by identifying columns
        id_cols = ["track", "race", "vehicle_id", "car_number", "lap_number", "timestamp"]
        id_cols = [c for c in id_cols if c in df.columns]
        
        try:
            # Pivot
            df_wide = df.pivot_table(
                index=id_cols,
                columns="param_name",
                values="param_value",
                aggfunc="mean"  # Average if multiple values per timestamp
            ).reset_index()
            
            # Flatten column names
            df_wide.columns.name = None
            
            print(f"    Pivoted to {len(df_wide.columns)} columns")
            return df_wide
            
        except Exception as e:
            print(f"    Warning: Could not pivot: {e}")
            return df
    
    return df


def extract_telemetry_aggregates(df_wide: pd.DataFrame) -> pd.DataFrame:
    """
    Extract lap-level aggregates from telemetry data.
    
    Args:
        df_wide: Wide-format telemetry dataframe
        
    Returns:
        Lap-level aggregated telemetry features
    """
    # Group by track, race, car, and lap
    group_cols = ["track", "race", "car_number", "lap_number"]
    group_cols = [c for c in group_cols if c in df_wide.columns]
    
    if not group_cols:
        return df_wide
    
    # Find numeric telemetry columns (exclude metadata)
    meta_cols = ["track", "race", "vehicle_id", "car_number", "lap_number", "timestamp", "outing"]
    telemetry_cols = [c for c in df_wide.columns if c not in meta_cols]
    
    # Aggregate by lap
    agg_dict = {}
    for col in telemetry_cols:
        if df_wide[col].dtype in [np.float64, np.int64]:
            agg_dict[col] = ["mean", "max", "min", "std"]
    
    if agg_dict:
        df_agg = df_wide.groupby(group_cols).agg(agg_dict).reset_index()
        
        # Flatten column names
        df_agg.columns = [
            f"{col[0]}_{col[1]}" if col[1] else col[0]
            for col in df_agg.columns
        ]
        
        print(f"    Aggregated to {len(df_agg)} laps with {len(df_agg.columns)} features")
        return df_agg
    
    return df_wide


def load_and_sample_telemetry_files(
    file_paths: List[Path],
    sample_rate: float = 0.05,
    max_files: int = 6
) -> pd.DataFrame:
    """
    Load and sample telemetry files (large files, use low sample rate).
    
    Args:
        file_paths: List of paths to telemetry CSV files
        sample_rate: Fraction of rows to sample
        max_files: Maximum number of files to process
        
    Returns:
        Combined sampled telemetry dataframe
    """
    from .data_discovery import extract_metadata_from_path
    
    all_dfs = []
    
    # Limit number of files (telemetry is huge)
    file_paths = file_paths[:max_files]
    
    for file_path in file_paths:
        print(f"Loading: {file_path.name}")
        
        # Extract metadata
        meta = extract_metadata_from_path(file_path)
        track = meta["track"]
        race = meta["race"]
        
        try:
            # Sample telemetry
            df = sample_telemetry_file(file_path, sample_rate=sample_rate)
            
            # Pivot to wide format
            df_wide = pivot_telemetry_to_wide(df, track, race)
            
            # Extract lap-level aggregates
            df_agg = extract_telemetry_aggregates(df_wide)
            
            all_dfs.append(df_agg)
            print(f"  [OK] Processed {len(df_agg)} lap aggregates from {track} {race}")
            
        except Exception as e:
            print(f"  [ERROR] Error loading {file_path}: {e}")
            continue
    
    # Combine all dataframes
    if all_dfs:
        combined = pd.concat(all_dfs, ignore_index=True)
        print(f"\n[OK] Combined {len(all_dfs)} files into {len(combined)} lap aggregates")
        return combined
    else:
        return pd.DataFrame()


if __name__ == "__main__":
    from data_discovery import discover_dataset_files
    
    # Discover files
    dataset_dir = r"c:\Users\91902\Documents\Other_Projects\Toyoto_hack_the_track\dataset"
    files = discover_dataset_files(dataset_dir)
    
    # Load telemetry files (sample only)
    print("\n" + "=" * 80)
    print("LOADING TELEMETRY FILES (SAMPLED)")
    print("=" * 80 + "\n")
    print("Note: Sampling 5% of rows from first 6 telemetry files due to large size\n")
    
    df_telemetry = load_and_sample_telemetry_files(
        files["telemetry"],
        sample_rate=0.05,
        max_files=6
    )
    
    if len(df_telemetry) > 0:
        # Save to parquet
        output_path = Path(dataset_dir).parent / "data" / "clean" / "telemetry_sample.parquet"
        df_telemetry.to_parquet(output_path, index=False, compression="snappy")
        
        print(f"\n✓ Saved to: {output_path}")
        print(f"  Rows: {len(df_telemetry):,}")
        print(f"  Columns: {len(df_telemetry.columns)}")
        print(f"  Size: {output_path.stat().st_size / (1024*1024):.2f} MB")
        
        # Print summary
        print("\nSummary:")
        print(f"  Tracks: {df_telemetry['track'].nunique()}")
        print(f"  Races: {len(df_telemetry.groupby(['track', 'race']))}")
        print(f"  Cars: {df_telemetry['car_number'].nunique()}")
        print(f"  Laps: {len(df_telemetry):,}")
        
        # Show available telemetry parameters
        meta_cols = ["track", "race", "car_number", "lap_number"]
        param_cols = [c for c in df_telemetry.columns if c not in meta_cols]
        print(f"\nAvailable telemetry parameters: {len(param_cols)}")
        if param_cols:
            print("  " + ", ".join(param_cols[:10]))
            if len(param_cols) > 10:
                print(f"  ... and {len(param_cols) - 10} more")
    else:
        print("\n✗ No telemetry data loaded")
