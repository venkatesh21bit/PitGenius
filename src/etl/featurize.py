"""
Feature engineering for pit strategy prediction.

Creates ML-ready features from race analysis, weather, and telemetry data.
Focuses on features that predict optimal pit windows and tire/fuel consumption.
"""
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Tuple, Optional


def compute_pit_labels(df: pd.DataFrame) -> pd.DataFrame:
    """
    Robust pit stop labeling using multiple heuristics.
    
    Args:
        df: Race analysis dataframe
        
    Returns:
        Dataframe with pit_label and related columns
    """
    df = df.copy()
    
    # Sort by track, race, car, lap
    df = df.sort_values(['track', 'race', 'car_number', 'lap_number'])
    
    # Method 1: Explicit PIT_TIME column
    pit_from_column = df['pit_time_sec'].notna() & (df['pit_time_sec'] > 0)
    
    # Method 2: Long lap heuristic (lap > 1.5x median for that car/track)
    df['car_track_median_lap'] = df.groupby(['track', 'car_number'])['lap_time_sec'].transform('median')
    pit_from_long_lap = df['lap_time_sec'] > (df['car_track_median_lap'] * 1.5)
    
    # Method 3: Is_pit_lap flag if it exists
    if 'is_pit_lap' in df.columns:
        pit_from_flag = df['is_pit_lap']
    else:
        pit_from_flag = pd.Series(False, index=df.index)
    
    # Combine methods (any method indicates pit)
    df['pit_label'] = pit_from_column | pit_from_long_lap | pit_from_flag
    
    # Additional pit indicators
    df['pit_method'] = 'none'
    df.loc[pit_from_column, 'pit_method'] = 'pit_time'
    df.loc[pit_from_long_lap & ~pit_from_column, 'pit_method'] = 'long_lap'
    df.loc[pit_from_flag & ~pit_from_column & ~pit_from_long_lap, 'pit_method'] = 'flag'
    
    # Mark laps just before pit (predictive target)
    df['will_pit_next_lap'] = df.groupby(['track', 'race', 'car_number'])['pit_label'].shift(-1).fillna(False)
    df['will_pit_within_3_laps'] = (
        df.groupby(['track', 'race', 'car_number'])['pit_label'].shift(-1).fillna(False) |
        df.groupby(['track', 'race', 'car_number'])['pit_label'].shift(-2).fillna(False) |
        df.groupby(['track', 'race', 'car_number'])['pit_label'].shift(-3).fillna(False)
    )
    
    return df


def compute_stint_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute detailed stint-based features.
    
    Args:
        df: Race analysis dataframe with pit_label
        
    Returns:
        Dataframe with stint features
    """
    df = df.copy()
    
    # Ensure proper sorting
    df = df.sort_values(['track', 'race', 'car_number', 'lap_number'])
    
    # Stint number (increments at each pit)
    df['stint_number'] = df.groupby(['track', 'race', 'car_number'])['pit_label'].cumsum()
    
    # Laps since last pit
    df['laps_since_pit'] = df.groupby(['track', 'race', 'car_number', 'stint_number']).cumcount()
    
    # Tire age in laps (same as laps_since_pit but more descriptive)
    df['tire_age_laps'] = df['laps_since_pit']
    
    # Stint length (total laps in this stint)
    df['stint_total_laps'] = df.groupby(['track', 'race', 'car_number', 'stint_number'])['lap_number'].transform('count')
    
    # Stint progress (0 to 1)
    df['stint_progress'] = df['laps_since_pit'] / df['stint_total_laps'].clip(lower=1)
    
    # Laps remaining in race
    df['laps_remaining'] = df.groupby(['track', 'race', 'car_number'])['lap_number'].transform('max') - df['lap_number']
    
    return df


def compute_lap_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute lap time degradation and trend features.
    
    Args:
        df: Race analysis dataframe
        
    Returns:
        Dataframe with lap time features
    """
    df = df.copy()
    
    # Personal best lap (for each car)
    df['personal_best_lap'] = df.groupby(['track', 'race', 'car_number'])['lap_time_sec'].transform('min')
    
    # Best lap in current stint
    df['stint_best_lap'] = df.groupby(['track', 'race', 'car_number', 'stint_number'])['lap_time_sec'].transform('min')
    
    # Lap time delta from personal best
    df['lap_time_delta'] = df['lap_time_sec'] - df['personal_best_lap']
    
    # Lap time delta from stint best
    df['lap_time_delta_from_stint_best'] = df['lap_time_sec'] - df['stint_best_lap']
    
    # Rolling averages (last N laps)
    for window in [3, 5]:
        df[f'lap_time_rolling_{window}'] = (
            df.groupby(['track', 'race', 'car_number'])['lap_time_sec']
            .transform(lambda x: x.rolling(window, min_periods=1).mean())
        )
        
        # Rolling trend (difference from window laps ago)
        df[f'lap_time_trend_{window}'] = (
            df.groupby(['track', 'race', 'car_number'])['lap_time_sec'].diff(window)
        )
    
    # Degradation rate (lap time increase per lap in stint)
    df['degradation_rate'] = (
        df.groupby(['track', 'race', 'car_number', 'stint_number'])['lap_time_sec']
        .transform(lambda x: (x - x.iloc[0]) / (x.reset_index(drop=True).index + 1))
    )
    
    # Is this lap slower than previous?
    df['is_slower_than_prev'] = (
        df.groupby(['track', 'race', 'car_number'])['lap_time_sec'].diff() > 0
    )
    
    # Consecutive slow laps counter
    df['consecutive_slow_laps'] = (
        df.groupby(['track', 'race', 'car_number'])['is_slower_than_prev']
        .transform(lambda x: x.groupby((~x).cumsum()).cumsum())
    )
    
    return df


def compute_sector_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute sector-based performance features.
    
    Args:
        df: Race analysis dataframe
        
    Returns:
        Dataframe with sector features
    """
    df = df.copy()
    
    sector_cols = ['sector1_sec', 'sector2_sec', 'sector3_sec']
    available_sectors = [col for col in sector_cols if col in df.columns]
    
    if not available_sectors:
        return df
    
    for sector in available_sectors:
        # Best sector time
        df[f'{sector}_best'] = df.groupby(['track', 'race', 'car_number'])[sector].transform('min')
        
        # Delta from best
        df[f'{sector}_delta'] = df[sector] - df[f'{sector}_best']
        
        # Rolling average
        df[f'{sector}_rolling_3'] = (
            df.groupby(['track', 'race', 'car_number'])[sector]
            .transform(lambda x: x.rolling(3, min_periods=1).mean())
        )
        
        # Degradation within stint
        df[f'{sector}_stint_delta'] = (
            df.groupby(['track', 'race', 'car_number', 'stint_number'])[sector]
            .transform(lambda x: x - x.iloc[0] if len(x) > 0 else 0)
        )
    
    # Total sector degradation (sum of all sectors)
    sector_delta_cols = [f'{s}_delta' for s in available_sectors]
    if all(col in df.columns for col in sector_delta_cols):
        df['total_sector_delta'] = df[sector_delta_cols].sum(axis=1)
    
    return df


def estimate_fuel_consumption(df: pd.DataFrame) -> pd.DataFrame:
    """
    Estimate fuel consumption and remaining fuel laps.
    
    Based on lap times and speeds (faster laps = more fuel).
    
    Args:
        df: Race analysis dataframe
        
    Returns:
        Dataframe with fuel features
    """
    df = df.copy()
    
    # Estimate fuel per lap (proxy from lap time and speed)
    # Faster laps (shorter time) with higher speed = more fuel
    # This is a simplified model
    
    if 'avg_speed_kph' in df.columns and 'lap_time_sec' in df.columns:
        # Normalize by track (different tracks have different fuel needs)
        df['track_avg_speed'] = df.groupby('track')['avg_speed_kph'].transform('mean')
        df['track_avg_lap_time'] = df.groupby('track')['lap_time_sec'].transform('mean')
        
        # Relative fuel consumption (1.0 = average for track)
        df['relative_fuel_consumption'] = (
            (df['avg_speed_kph'] / df['track_avg_speed']) * 
            (df['track_avg_lap_time'] / df['lap_time_sec'])
        )
        
        # Cumulative fuel used in stint (relative units)
        df['stint_fuel_used'] = (
            df.groupby(['track', 'race', 'car_number', 'stint_number'])['relative_fuel_consumption']
            .cumsum()
        )
        
        # Estimated fuel rate (fuel per lap in stint)
        df['fuel_rate'] = (
            df.groupby(['track', 'race', 'car_number', 'stint_number'])['relative_fuel_consumption']
            .transform('mean')
        )
    
    # Estimate laps remaining on fuel
    # Assume tank size = median stint length * 1.2
    median_stint_length = df.groupby(['track', 'race'])['stint_total_laps'].median().median()
    assumed_tank_laps = median_stint_length * 1.2
    
    if 'stint_fuel_used' in df.columns:
        df['estimated_fuel_laps'] = assumed_tank_laps - df['stint_fuel_used']
    else:
        # Fallback: estimate from laps remaining in typical stint
        df['estimated_fuel_laps'] = assumed_tank_laps - df['laps_since_pit']
    
    df['estimated_fuel_laps'] = df['estimated_fuel_laps'].clip(lower=0)
    
    # Fuel critical flag (< 3 laps remaining)
    df['fuel_critical'] = df['estimated_fuel_laps'] < 3
    
    return df


def compute_position_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute race position and gap features.
    
    Args:
        df: Race analysis dataframe
        
    Returns:
        Dataframe with position features
    """
    df = df.copy()
    
    # Calculate position at each lap (based on elapsed time)
    if 'elapsed_sec' in df.columns:
        df['position'] = (
            df.groupby(['track', 'race', 'lap_number'])['elapsed_sec']
            .rank(method='min')
        )
        
        # Gap to leader
        df['leader_time'] = df.groupby(['track', 'race', 'lap_number'])['elapsed_sec'].transform('min')
        df['gap_to_leader'] = df['elapsed_sec'] - df['leader_time']
        
        # Gap to car ahead
        df = df.sort_values(['track', 'race', 'lap_number', 'elapsed_sec'])
        df['gap_to_ahead'] = (
            df.groupby(['track', 'race', 'lap_number'])['elapsed_sec'].diff()
        )
        
        # Position changes (gained/lost)
        df['position_change'] = (
            -df.groupby(['track', 'race', 'car_number'])['position'].diff()
        )
        
        # In top 10?
        df['in_top_10'] = df['position'] <= 10
    
    return df


def compute_competitor_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute features based on competitor behavior.
    
    Args:
        df: Race analysis dataframe
        
    Returns:
        Dataframe with competitor features
    """
    df = df.copy()
    
    # Count cars that have pitted by this lap
    df['cars_pitted_count'] = (
        df.groupby(['track', 'race', 'lap_number'])['pit_label']
        .transform('sum')
    )
    
    # Percentage of field that has pitted
    df['cars_total'] = df.groupby(['track', 'race', 'lap_number'])['car_number'].transform('count')
    df['pct_field_pitted'] = df['cars_pitted_count'] / df['cars_total']
    
    # Average stint length of competitors (those who have pitted)
    df['competitor_avg_stint_length'] = (
        df[df['pit_label']].groupby(['track', 'race'])['laps_since_pit']
        .transform('mean')
    )
    
    # Fill forward for laps where no one pitted
    df['competitor_avg_stint_length'] = (
        df.groupby(['track', 'race'])['competitor_avg_stint_length']
        .fillna(method='ffill')
    )
    
    # Am I on same strategy as majority?
    df['on_majority_strategy'] = (
        (df['laps_since_pit'] - df['competitor_avg_stint_length']).abs() < 3
    )
    
    return df


def compute_track_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute track-specific features.
    
    Args:
        df: Race analysis dataframe
        
    Returns:
        Dataframe with track features
    """
    df = df.copy()
    
    # Track length proxy (average lap time)
    df['track_length_proxy'] = df.groupby('track')['lap_time_sec'].transform('median')
    
    # Track speed classification
    df['track_speed_class'] = pd.cut(
        df['track_length_proxy'],
        bins=[0, 120, 150, 200],
        labels=['fast', 'medium', 'slow']
    )
    
    # Typical stint length for this track
    df['track_typical_stint'] = (
        df[df['pit_label']].groupby('track')['laps_since_pit'].transform('median')
    )
    
    # Fill for tracks with no pits yet
    df['track_typical_stint'] = df.groupby('track')['track_typical_stint'].fillna(method='ffill').fillna(method='bfill')
    
    # How does my stint compare to track typical?
    df['stint_vs_typical'] = df['laps_since_pit'] - df['track_typical_stint']
    
    return df


def compute_weather_features(df: pd.DataFrame, df_weather: pd.DataFrame) -> pd.DataFrame:
    """
    Add weather features to race data.
    
    Args:
        df: Race analysis dataframe
        df_weather: Weather dataframe
        
    Returns:
        Dataframe with weather features
    """
    # Simplified: use average weather per race
    # In production, would join on timestamp
    
    weather_agg = df_weather.groupby(['track', 'race']).agg({
        'air_temp_c': 'mean',
        'humidity_pct': 'mean',
        'wind_speed_kph': 'mean',
        'rain': 'max'
    }).reset_index()
    
    weather_agg.columns = ['track', 'race', 'weather_temp', 'weather_humidity', 
                           'weather_wind', 'weather_rain']
    
    df = df.merge(weather_agg, on=['track', 'race'], how='left')
    
    # Temperature impact on tire wear
    if 'estimated_track_temp_c' in df.columns:
        df['temp_tire_wear_factor'] = (df['estimated_track_temp_c'] - 25) / 10
        df['temp_tire_wear_factor'] = df['temp_tire_wear_factor'].clip(-2, 2)
    
    return df


def create_interaction_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Create interaction features (combinations of existing features).
    
    Args:
        df: Dataframe with base features
        
    Returns:
        Dataframe with interaction features
    """
    df = df.copy()
    
    # Tire age × track temp (hot + old tires = critical)
    if 'tire_age_laps' in df.columns and 'estimated_track_temp_c' in df.columns:
        df['tire_thermal_stress'] = df['tire_age_laps'] * (df['estimated_track_temp_c'] / 30)
    
    # Lap time delta × tire age (degradation severity)
    if 'lap_time_delta' in df.columns and 'tire_age_laps' in df.columns:
        df['degradation_severity'] = df['lap_time_delta'] * df['tire_age_laps']
    
    # Position × laps remaining (pressure factor)
    if 'position' in df.columns and 'laps_remaining' in df.columns:
        df['race_pressure'] = df['position'] * (20 - df['laps_remaining'].clip(0, 20))
    
    # Fuel critical × laps remaining
    if 'fuel_critical' in df.columns and 'laps_remaining' in df.columns:
        df['fuel_strategy_risk'] = df['fuel_critical'].astype(int) * df['laps_remaining']
    
    return df


def engineer_features(
    df_race: pd.DataFrame,
    df_weather: Optional[pd.DataFrame] = None,
    include_target: bool = True
) -> pd.DataFrame:
    """
    Main feature engineering pipeline.
    
    Args:
        df_race: Race analysis dataframe
        df_weather: Optional weather dataframe
        include_target: Whether to include pit prediction targets
        
    Returns:
        Dataframe with all engineered features
    """
    print("Starting feature engineering...")
    
    # 1. Pit labels
    print("  [1/10] Computing pit labels...")
    df = compute_pit_labels(df_race)
    print(f"    Found {df['pit_label'].sum()} pit stops")
    
    # 2. Stint features
    print("  [2/10] Computing stint features...")
    df = compute_stint_features(df)
    
    # 3. Lap time features
    print("  [3/10] Computing lap time features...")
    df = compute_lap_time_features(df)
    
    # 4. Sector features
    print("  [4/10] Computing sector features...")
    df = compute_sector_features(df)
    
    # 5. Fuel estimation
    print("  [5/10] Estimating fuel consumption...")
    df = estimate_fuel_consumption(df)
    
    # 6. Position features
    print("  [6/10] Computing position features...")
    df = compute_position_features(df)
    
    # 7. Competitor features
    print("  [7/10] Computing competitor features...")
    df = compute_competitor_features(df)
    
    # 8. Track features
    print("  [8/10] Computing track features...")
    df = compute_track_features(df)
    
    # 9. Weather features
    if df_weather is not None:
        print("  [9/10] Adding weather features...")
        df = compute_weather_features(df, df_weather)
    else:
        print("  [9/10] Skipping weather features (no data provided)")
    
    # 10. Interaction features
    print("  [10/10] Creating interaction features...")
    df = create_interaction_features(df)
    
    # Remove rows that are pit laps (can't predict during pit)
    if include_target:
        # Keep target columns
        target_cols = ['will_pit_next_lap', 'will_pit_within_3_laps']
    else:
        target_cols = []
    
    print(f"\nFeature engineering complete!")
    print(f"  Total features: {len(df.columns)}")
    print(f"  Total rows: {len(df):,}")
    
    return df


def select_model_features(df: pd.DataFrame) -> Tuple[pd.DataFrame, list]:
    """
    Select best features for modeling.
    
    Args:
        df: Dataframe with all engineered features
        
    Returns:
        Tuple of (dataframe with selected features, list of feature names)
    """
    # Define feature groups
    
    # Core stint features
    stint_features = [
        'tire_age_laps', 'laps_since_pit', 'stint_progress', 'laps_remaining',
        'stint_total_laps', 'stint_number'
    ]
    
    # Lap time features
    lap_time_features = [
        'lap_time_delta', 'lap_time_delta_from_stint_best',
        'lap_time_rolling_3', 'lap_time_rolling_5',
        'lap_time_trend_3', 'lap_time_trend_5',
        'degradation_rate', 'consecutive_slow_laps'
    ]
    
    # Sector features (if available)
    sector_features = [
        'sector1_sec_delta', 'sector2_sec_delta', 'sector3_sec_delta',
        'total_sector_delta'
    ]
    
    # Fuel features
    fuel_features = [
        'estimated_fuel_laps', 'fuel_critical', 'relative_fuel_consumption',
        'fuel_rate'
    ]
    
    # Position features
    position_features = [
        'position', 'gap_to_leader', 'gap_to_ahead', 'in_top_10'
    ]
    
    # Competitor features
    competitor_features = [
        'pct_field_pitted', 'competitor_avg_stint_length', 'on_majority_strategy'
    ]
    
    # Track features
    track_features = [
        'track_length_proxy', 'track_typical_stint', 'stint_vs_typical'
    ]
    
    # Weather features
    weather_features = [
        'weather_temp', 'weather_humidity', 'estimated_track_temp_c',
        'temp_tire_wear_factor'
    ]
    
    # Interaction features
    interaction_features = [
        'tire_thermal_stress', 'degradation_severity', 'race_pressure'
    ]
    
    # Combine all
    all_feature_candidates = (
        stint_features + lap_time_features + sector_features + 
        fuel_features + position_features + competitor_features +
        track_features + weather_features + interaction_features
    )
    
    # Filter to features that actually exist
    available_features = [f for f in all_feature_candidates if f in df.columns]
    
    # Add categorical encodings
    categorical_features = []
    if 'track' in df.columns:
        categorical_features.append('track')
    if 'track_speed_class' in df.columns:
        categorical_features.append('track_speed_class')
    
    print(f"\nSelected {len(available_features)} numerical features")
    print(f"Selected {len(categorical_features)} categorical features")
    
    return df, available_features, categorical_features


def save_features(df: pd.DataFrame, output_path: Path):
    """Save engineered features to parquet."""
    df.to_parquet(output_path, index=False, compression='snappy')
    
    file_size_mb = output_path.stat().st_size / (1024 * 1024)
    print(f"\n[OK] Saved features to: {output_path}")
    print(f"  Rows: {len(df):,}")
    print(f"  Columns: {len(df.columns)}")
    print(f"  Size: {file_size_mb:.2f} MB")


def main():
    """Run feature engineering pipeline."""
    data_dir = Path(r"c:\Users\91902\Documents\Other_Projects\Toyoto_hack_the_track\data\clean")
    
    print("=" * 80)
    print("FEATURE ENGINEERING FOR PIT STRATEGY PREDICTION")
    print("=" * 80)
    
    # Load data
    print("\nLoading data...")
    df_race = pd.read_parquet(data_dir / "race_analysis.parquet")
    df_weather = pd.read_parquet(data_dir / "weather.parquet")
    
    print(f"  Race data: {len(df_race):,} rows")
    print(f"  Weather data: {len(df_weather):,} rows")
    
    # Engineer features
    print("\n" + "=" * 80)
    df_features = engineer_features(df_race, df_weather, include_target=True)
    
    # Select model features
    print("\n" + "=" * 80)
    print("FEATURE SELECTION")
    print("=" * 80)
    df_model, numerical_features, categorical_features = select_model_features(df_features)
    
    # Print feature summary
    print("\nNumerical features:")
    for i, feat in enumerate(numerical_features[:20], 1):
        if feat in df_model.columns:
            print(f"  {i:2d}. {feat}")
    if len(numerical_features) > 20:
        print(f"  ... and {len(numerical_features) - 20} more")
    
    print(f"\nCategorical features: {categorical_features}")
    
    # Print target distribution
    print("\n" + "=" * 80)
    print("TARGET VARIABLE DISTRIBUTION")
    print("=" * 80)
    
    if 'will_pit_within_3_laps' in df_model.columns:
        target = df_model['will_pit_within_3_laps']
        print(f"\nwill_pit_within_3_laps:")
        print(f"  Positive (will pit): {target.sum():,} ({target.sum()/len(target)*100:.2f}%)")
        print(f"  Negative (no pit): {(~target).sum():,} ({(~target).sum()/len(target)*100:.2f}%)")
    
    # Save features
    output_path = data_dir / "features_engineered.parquet"
    save_features(df_features, output_path)
    
    # Save feature names for modeling
    feature_list_path = data_dir / "feature_list.txt"
    with open(feature_list_path, 'w') as f:
        f.write("# Numerical Features\n")
        for feat in numerical_features:
            f.write(f"{feat}\n")
        f.write("\n# Categorical Features\n")
        for feat in categorical_features:
            f.write(f"{feat}\n")
    
    print(f"\n[OK] Saved feature list to: {feature_list_path}")
    
    print("\n" + "=" * 80)
    print("FEATURE ENGINEERING COMPLETE")
    print("=" * 80)
    print("\nNext step: Train models")
    print("  python src/models/train.py")


if __name__ == "__main__":
    main()
