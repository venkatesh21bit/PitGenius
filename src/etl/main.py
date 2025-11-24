"""
Main ETL pipeline orchestrator.
Runs all ingestion steps and generates summary report.
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from etl.data_discovery import discover_dataset_files, print_discovery_summary
from etl.ingest_race_analysis import load_all_analysis_files, compute_stint_features
from etl.ingest_weather import load_all_weather_files, aggregate_weather_by_time_window
from etl.ingest_telemetry import load_and_sample_telemetry_files
from etl.estimate_track_temp import apply_track_temp_estimation


def main():
    """Run the complete ETL pipeline."""
    
    # Configuration
    dataset_dir = r"c:\Users\91902\Documents\Other_Projects\Toyoto_hack_the_track\dataset"
    output_dir = Path(dataset_dir).parent / "data" / "clean"
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 80)
    print("TOYOTA GR CUP RACE DATA ETL PIPELINE")
    print("=" * 80)
    
    # Step 1: Discover files
    print("\n[1/4] Discovering dataset files...")
    files = discover_dataset_files(dataset_dir)
    print_discovery_summary(files)
    
    # Step 2: Load and process race analysis data
    print("\n[2/4] Loading race analysis data...")
    print("=" * 80)
    df_analysis = load_all_analysis_files(files["analysis"])
    
    if len(df_analysis) > 0:
        print("\nComputing stint features...")
        df_analysis = compute_stint_features(df_analysis)
    
    # Step 3: Load and process weather data
    print("\n[3/4] Loading weather data...")
    print("=" * 80)
    df_weather = load_all_weather_files(files["weather"])
    
    if len(df_weather) > 0:
        # Save raw weather
        output_path_raw = output_dir / "weather_raw.parquet"
        df_weather.to_parquet(output_path_raw, index=False, compression="snappy")
        
        print(f"\n[OK] Saved raw weather to: {output_path_raw}")
        print(f"  Rows: {len(df_weather):,}")
        
        # Aggregate by time window
        print("\nAggregating weather by 2-minute windows...")
        df_weather_agg = aggregate_weather_by_time_window(df_weather, window_minutes=2)
        
        output_path_agg = output_dir / "weather.parquet"
        df_weather_agg.to_parquet(output_path_agg, index=False, compression="snappy")
        
        print(f"\n[OK] Saved aggregated weather to: {output_path_agg}")
        print(f"  Rows: {len(df_weather_agg):,}")
        print(f"  Size: {output_path_agg.stat().st_size / (1024):.2f} KB")
    
    # Step 3.5: Estimate track temperature
    if len(df_analysis) > 0 and len(df_weather) > 0:
        print("\n[3.5/4] Estimating track temperature...")
        print("=" * 80)
        print("Using air temp, humidity, time-of-day, and lap time patterns\n")
        
        df_analysis = apply_track_temp_estimation(df_analysis, df_weather, method='simple')
        
        print(f"\n[OK] Track temperature estimated")
        print(f"  Range: {df_analysis['estimated_track_temp_c'].min():.1f}°C - {df_analysis['estimated_track_temp_c'].max():.1f}°C")
        print(f"  Mean: {df_analysis['estimated_track_temp_c'].mean():.1f}°C")
        print(f"  Avg track-air delta: {(df_analysis['estimated_track_temp_c'] - df_analysis['air_temp_c']).mean():.1f}°C")
        
        # Save version with track temp
        output_path = output_dir / "race_analysis.parquet"
        df_analysis.to_parquet(output_path, index=False, compression="snappy")
        
        print(f"\n[OK] Saved race analysis to: {output_path}")
        print(f"  Rows: {len(df_analysis):,}")
        print(f"  Columns: {len(df_analysis.columns)}")
        print(f"  Size: {output_path.stat().st_size / (1024*1024):.2f} MB")
    
    # Step 4: Load and process telemetry data (sampled)
    print("\n[4/4] Loading telemetry data (sampled)...")
    print("=" * 80)
    print("Note: Sampling 5% of rows from first 6 telemetry files due to large size\n")
    
    df_telemetry = load_and_sample_telemetry_files(
        files["telemetry"],
        sample_rate=0.05,
        max_files=6
    )
    
    if len(df_telemetry) > 0:
        output_path = output_dir / "telemetry_sample.parquet"
        df_telemetry.to_parquet(output_path, index=False, compression="snappy")
        
        print(f"\n[OK] Saved telemetry sample to: {output_path}")
        print(f"  Rows: {len(df_telemetry):,}")
        print(f"  Columns: {len(df_telemetry.columns)}")
        print(f"  Size: {output_path.stat().st_size / (1024*1024):.2f} MB")
    
    # Final summary
    print("\n" + "=" * 80)
    print("ETL PIPELINE COMPLETE")
    print("=" * 80)
    
    print("\nOutput files in:", output_dir)
    print("\nGenerated files:")
    for file in sorted(output_dir.glob("*.parquet")):
        size_mb = file.stat().st_size / (1024 * 1024)
        print(f"  [OK] {file.name:<30} ({size_mb:>8.2f} MB)")
    
    # Data summary
    print("\n" + "=" * 80)
    print("DATA SUMMARY")
    print("=" * 80)
    
    if len(df_analysis) > 0:
        print("\nRace Analysis:")
        print(f"  Total laps: {len(df_analysis):,}")
        print(f"  Tracks: {df_analysis['track'].nunique()}")
        print(f"  Races: {len(df_analysis.groupby(['track', 'race']))}")
        print(f"  Cars: {df_analysis['car_number'].nunique()}")
        print(f"  Pit stops: {df_analysis['is_pit_lap'].sum():,}")
        print(f"  Avg lap time: {df_analysis['lap_time_sec'].mean():.2f}s")
        print(f"  Avg speed: {df_analysis['avg_speed_kph'].mean():.1f} km/h")
    
    if len(df_weather) > 0:
        print("\nWeather:")
        print(f"  Measurements: {len(df_weather):,}")
        print(f"  Temp range: {df_weather['air_temp_c'].min():.1f}°C - {df_weather['air_temp_c'].max():.1f}°C")
        print(f"  Avg humidity: {df_weather['humidity_pct'].mean():.1f}%")
        print(f"  Rain events: {int(df_weather['rain'].sum())}")
    
    if len(df_telemetry) > 0:
        print("\nTelemetry (sampled):")
        print(f"  Lap aggregates: {len(df_telemetry):,}")
        print(f"  Telemetry parameters: {len([c for c in df_telemetry.columns if c not in ['track', 'race', 'car_number', 'lap_number']])}")
    
    print("\n[SUCCESS] Pipeline completed successfully!")
    print("\nNext steps:")
    print("  1. Explore data: python src/etl/explore_data.py")
    print("  2. Analyze track temp: python src/etl/analyze_track_temp.py")
    print("  3. Feature engineering: python src/etl/featurize.py")
    print("  4. Train models: python src/models/train.py")


if __name__ == "__main__":
    main()
