"""
Estimate missing track temperature from available features.

Track temp affects tire wear and lap times, but sensor data is mostly missing.
We approximate it using:
- Air temperature (primary driver)
- Humidity (affects heat dissipation)
- Time of day (sun angle/intensity)
- Rolling best lap times (proxy for grip/track evolution)
"""
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
from sklearn.linear_model import LinearRegression


def extract_time_of_day_features(df: pd.DataFrame, timestamp_col: str = 'timestamp') -> pd.DataFrame:
    """
    Extract time-of-day features from timestamp.
    
    Args:
        df: Dataframe with timestamp column
        timestamp_col: Name of timestamp column
        
    Returns:
        Dataframe with added time features
    """
    df = df.copy()
    
    if timestamp_col in df.columns:
        # Parse timestamp if not already datetime
        if not pd.api.types.is_datetime64_any_dtype(df[timestamp_col]):
            df[timestamp_col] = pd.to_datetime(df[timestamp_col], errors='coerce')
        
        # Extract hour and minute
        df['hour_of_day'] = df[timestamp_col].dt.hour
        df['minute_of_hour'] = df[timestamp_col].dt.minute
        
        # Calculate minutes since midnight (continuous time metric)
        df['minutes_since_midnight'] = df['hour_of_day'] * 60 + df['minute_of_hour']
        
        # Sun intensity proxy (simple parabolic model peaking at noon)
        # Assumes races between 8am-6pm, peak at 1pm
        df['sun_intensity'] = 1 - ((df['hour_of_day'] - 13) / 7) ** 2
        df['sun_intensity'] = df['sun_intensity'].clip(0, 1)
        
    return df


def calculate_track_evolution(df: pd.DataFrame) -> pd.DataFrame:
    """
    Calculate track evolution metrics (rubber laid down, improving grip).
    
    Args:
        df: Race analysis dataframe
        
    Returns:
        Dataframe with track evolution features
    """
    df = df.copy()
    
    # Sort by track, race, and lap number
    df = df.sort_values(['track', 'race', 'lap_number'])
    
    # Calculate session progress (0 to 1)
    df['session_progress'] = (
        df.groupby(['track', 'race'])['lap_number']
        .transform(lambda x: (x - x.min()) / (x.max() - x.min()))
    )
    
    # Rolling best lap time (track evolution indicator)
    # As track rubbers in, best times improve
    df['rolling_best_lap'] = (
        df.groupby(['track', 'race'])['lap_time_sec']
        .transform(lambda x: x.expanding().min())
    )
    
    # Track improvement rate (how much faster than initial best)
    first_best = df.groupby(['track', 'race'])['lap_time_sec'].transform('first')
    df['track_improvement_pct'] = (
        (first_best - df['rolling_best_lap']) / first_best * 100
    )
    
    return df


def estimate_track_temp_simple(df: pd.DataFrame) -> pd.DataFrame:
    """
    Simple heuristic model for track temperature estimation.
    
    Track temp ≈ Air temp + Offset based on sun + humidity adjustment
    
    Args:
        df: Dataframe with air_temp_c, humidity_pct, sun_intensity
        
    Returns:
        Dataframe with estimated_track_temp_c column
    """
    df = df.copy()
    
    # Base: track temp starts from air temp
    df['estimated_track_temp_c'] = df['air_temp_c'].copy()
    
    # Adjustment 1: Sun heating (track heats 10-25°C above air in direct sun)
    # Peak heating at noon, less in morning/evening
    if 'sun_intensity' in df.columns:
        sun_heating = df['sun_intensity'] * 20  # Max 20°C heating
        df['estimated_track_temp_c'] += sun_heating
    else:
        # Default mid-day assumption
        df['estimated_track_temp_c'] += 15
    
    # Adjustment 2: Humidity reduces heating (moisture dissipates heat)
    # High humidity → less track heating
    if 'humidity_pct' in df.columns:
        humidity_factor = (100 - df['humidity_pct']) / 100  # 0 to 1
        df['estimated_track_temp_c'] = (
            df['air_temp_c'] + 
            (df['estimated_track_temp_c'] - df['air_temp_c']) * humidity_factor
        )
    
    # Clip to reasonable range (track temp rarely below air or above 60°C)
    df['estimated_track_temp_c'] = df['estimated_track_temp_c'].clip(
        lower=df['air_temp_c'],
        upper=60
    )
    
    return df


def estimate_track_temp_from_lap_times(df: pd.DataFrame) -> pd.DataFrame:
    """
    Estimate track temp from lap time patterns (data-driven approach).
    
    Better grip → faster laps → likely cooler track (or better rubber)
    We use rolling best lap as inverse proxy for track temp.
    
    Args:
        df: Race analysis dataframe with lap times and weather
        
    Returns:
        Dataframe with refined track temp estimates
    """
    df = df.copy()
    
    # Calculate track evolution if not already done
    if 'track_improvement_pct' not in df.columns:
        df = calculate_track_evolution(df)
    
    # Use track improvement as inverse temp proxy
    # More improvement → cooler track OR more rubber (both improve grip)
    # We model this as a refinement factor
    
    if 'estimated_track_temp_c' in df.columns and 'track_improvement_pct' in df.columns:
        # As track improves, we assume it's either:
        # 1) Cooled down (evening races)
        # 2) More rubber laid down (compensates for heat)
        # Both reduce effective "thermal load" on tires
        
        improvement_cooling = df['track_improvement_pct'] * 0.3  # 3% improvement ≈ 1°C cooler effective temp
        df['estimated_track_temp_c'] = df['estimated_track_temp_c'] - improvement_cooling
        
        # Clip again
        df['estimated_track_temp_c'] = df['estimated_track_temp_c'].clip(
            lower=df['air_temp_c'] - 5,  # Can be slightly below air (rain, shade)
            upper=60
        )
    
    return df


def train_track_temp_model(df_race: pd.DataFrame, df_weather: pd.DataFrame) -> LinearRegression:
    """
    Train a regression model to predict track temp from available features.
    
    Uses actual track_temp_c where available to learn relationships.
    
    Args:
        df_race: Race analysis dataframe
        df_weather: Weather dataframe
        
    Returns:
        Trained sklearn model (or None if insufficient data)
    """
    # Join race and weather data
    # This is simplified - in practice you'd join on timestamp proximity
    df_merged = df_race.merge(
        df_weather[['track', 'race', 'air_temp_c', 'humidity_pct', 'wind_speed_kph']].drop_duplicates(),
        on=['track', 'race'],
        how='left'
    )
    
    # Add time features
    if 'elapsed_sec' in df_merged.columns:
        df_merged['session_minutes'] = df_merged['elapsed_sec'] / 60
    
    # Filter to rows where we have actual track temp
    df_with_track_temp = df_merged[df_merged['track_temp_c'].notna()]
    
    if len(df_with_track_temp) < 50:
        print(f"Warning: Only {len(df_with_track_temp)} samples with track_temp_c - insufficient for training")
        return None
    
    # Define features
    feature_cols = ['air_temp_c', 'humidity_pct', 'wind_speed_kph', 'session_minutes']
    feature_cols = [c for c in feature_cols if c in df_with_track_temp.columns]
    
    X = df_with_track_temp[feature_cols].fillna(0)
    y = df_with_track_temp['track_temp_c']
    
    # Train simple linear model
    model = LinearRegression()
    model.fit(X, y)
    
    print(f"Trained track temp model on {len(X)} samples")
    print(f"Features: {feature_cols}")
    print(f"Coefficients: {dict(zip(feature_cols, model.coef_))}")
    print(f"Intercept: {model.intercept_:.2f}")
    
    return model


def apply_track_temp_estimation(
    df_race: pd.DataFrame, 
    df_weather: pd.DataFrame,
    method: str = 'simple'
) -> pd.DataFrame:
    """
    Apply track temperature estimation to race data.
    
    Args:
        df_race: Race analysis dataframe
        df_weather: Weather dataframe
        method: 'simple' (heuristic) or 'ml' (learned from data)
        
    Returns:
        Race dataframe with estimated_track_temp_c
    """
    # Merge weather data with race data
    # Use closest time window
    df_race = df_race.copy()
    
    # Add weather features (simplified - assumes one weather reading per race)
    weather_summary = df_weather.groupby(['track', 'race']).agg({
        'air_temp_c': 'mean',
        'humidity_pct': 'mean',
        'wind_speed_kph': 'mean'
    }).reset_index()
    
    df_race = df_race.merge(weather_summary, on=['track', 'race'], how='left', suffixes=('', '_weather'))
    
    # Use weather columns if not already present
    if 'air_temp_c' not in df_race.columns and 'air_temp_c_weather' in df_race.columns:
        df_race['air_temp_c'] = df_race['air_temp_c_weather']
        df_race['humidity_pct'] = df_race['humidity_pct_weather']
        df_race['wind_speed_kph'] = df_race['wind_speed_kph_weather']
    
    # Add time features
    if 'elapsed_sec' in df_race.columns:
        # Estimate time of day from elapsed time
        # Assume races start around 1pm (13:00)
        race_start_hour = 13
        df_race['hour_of_day'] = race_start_hour + (df_race['elapsed_sec'] / 3600)
        df_race['hour_of_day'] = df_race['hour_of_day'].clip(8, 18)  # Daylight hours
        
        # Calculate sun intensity
        df_race['sun_intensity'] = 1 - ((df_race['hour_of_day'] - 13) / 7) ** 2
        df_race['sun_intensity'] = df_race['sun_intensity'].clip(0, 1)
    
    # Calculate track evolution
    df_race = calculate_track_evolution(df_race)
    
    if method == 'simple':
        # Heuristic model
        df_race = estimate_track_temp_simple(df_race)
        df_race = estimate_track_temp_from_lap_times(df_race)
    
    elif method == 'ml':
        # Try to train model from existing data
        model = train_track_temp_model(df_race, df_weather)
        
        if model is not None:
            feature_cols = ['air_temp_c', 'humidity_pct', 'wind_speed_kph']
            feature_cols = [c for c in feature_cols if c in df_race.columns]
            
            if 'elapsed_sec' in df_race.columns:
                df_race['session_minutes'] = df_race['elapsed_sec'] / 60
                feature_cols.append('session_minutes')
            
            X = df_race[feature_cols].fillna(0)
            df_race['estimated_track_temp_c'] = model.predict(X)
        else:
            # Fallback to simple method
            print("Falling back to simple heuristic method")
            df_race = estimate_track_temp_simple(df_race)
            df_race = estimate_track_temp_from_lap_times(df_race)
    
    return df_race


def main():
    """Test track temperature estimation."""
    data_dir = Path(r"c:\Users\91902\Documents\Other_Projects\Toyoto_hack_the_track\data\clean")
    
    print("=" * 80)
    print("TRACK TEMPERATURE ESTIMATION")
    print("=" * 80)
    
    # Load data
    print("\nLoading data...")
    df_race = pd.read_parquet(data_dir / "race_analysis.parquet")
    df_weather = pd.read_parquet(data_dir / "weather.parquet")
    
    print(f"Loaded {len(df_race)} laps and {len(df_weather)} weather measurements")
    
    # Check existing track temp data
    if 'track_temp_c' in df_race.columns:
        valid_track_temp = df_race['track_temp_c'].notna().sum()
        print(f"\nExisting track_temp_c: {valid_track_temp}/{len(df_race)} ({valid_track_temp/len(df_race)*100:.1f}%)")
    
    # Apply estimation
    print("\n[1] Applying simple heuristic method...")
    df_race_estimated = apply_track_temp_estimation(df_race, df_weather, method='simple')
    
    # Validate
    print("\nEstimation results:")
    print(f"  Estimated track temp range: {df_race_estimated['estimated_track_temp_c'].min():.1f}°C - {df_race_estimated['estimated_track_temp_c'].max():.1f}°C")
    print(f"  Mean estimated track temp: {df_race_estimated['estimated_track_temp_c'].mean():.1f}°C")
    print(f"  Mean air temp: {df_race_estimated['air_temp_c'].mean():.1f}°C")
    print(f"  Avg track-air delta: {(df_race_estimated['estimated_track_temp_c'] - df_race_estimated['air_temp_c']).mean():.1f}°C")
    
    # Show by track
    print("\nEstimated track temp by track:")
    track_temps = df_race_estimated.groupby('track').agg({
        'estimated_track_temp_c': 'mean',
        'air_temp_c': 'mean',
        'humidity_pct': 'mean'
    }).round(1)
    track_temps['track_air_delta'] = (track_temps['estimated_track_temp_c'] - track_temps['air_temp_c']).round(1)
    print(track_temps.sort_values('estimated_track_temp_c', ascending=False))
    
    # Save updated data
    output_path = data_dir / "race_analysis_with_track_temp.parquet"
    df_race_estimated.to_parquet(output_path, index=False, compression='snappy')
    print(f"\n[OK] Saved to: {output_path}")
    print(f"  Rows: {len(df_race_estimated):,}")
    print(f"  Size: {output_path.stat().st_size / (1024*1024):.2f} MB")
    
    # Show correlation with lap times
    print("\nCorrelation with lap time:")
    corr_data = df_race_estimated[['estimated_track_temp_c', 'lap_time_sec', 'air_temp_c']].corr()
    print(corr_data)
    
    print("\n" + "=" * 80)
    print("ESTIMATION COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()
