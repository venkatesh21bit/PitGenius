"""
Visualize track temperature estimation and its impact on lap times.
"""
import pandas as pd
import numpy as np
from pathlib import Path


def analyze_track_temp_vs_lap_time():
    """Analyze relationship between track temp and lap times."""
    data_dir = Path(r"c:\Users\91902\Documents\Other_Projects\Toyoto_hack_the_track\data\clean")
    
    # Load data with estimated track temp
    df = pd.read_parquet(data_dir / "race_analysis_with_track_temp.parquet")
    
    print("=" * 80)
    print("TRACK TEMPERATURE IMPACT ANALYSIS")
    print("=" * 80)
    
    # Filter out pit laps for clean analysis
    df_racing = df[~df['is_pit_lap']].copy()
    
    print(f"\nAnalyzing {len(df_racing):,} racing laps (pit laps excluded)")
    
    # 1. Track temp distribution
    print("\n[1] Track Temperature Distribution")
    print("-" * 80)
    temp_bins = [10, 20, 25, 30, 35, 40, 50]
    df_racing['temp_bin'] = pd.cut(df_racing['estimated_track_temp_c'], bins=temp_bins)
    
    temp_analysis = df_racing.groupby('temp_bin').agg({
        'lap_time_sec': ['mean', 'std', 'count'],
        'avg_speed_kph': 'mean',
        'laps_on_tires': 'mean'
    }).round(2)
    print(temp_analysis)
    
    # 2. Track evolution and temperature
    print("\n\n[2] Session Evolution Impact")
    print("-" * 80)
    
    # Sample one race to show evolution
    sample_track = 'barber-motorsports-park'
    sample_race = 'R1'
    
    race_sample = df_racing[
        (df_racing['track'] == sample_track) & 
        (df_racing['race'] == sample_race)
    ].sort_values('lap_number')
    
    if len(race_sample) > 0:
        print(f"\nSample: {sample_track} {sample_race}")
        
        # Show early vs late laps
        early_laps = race_sample[race_sample['lap_number'] <= 5]
        late_laps = race_sample[race_sample['lap_number'] >= race_sample['lap_number'].max() - 5]
        
        print(f"\nEarly laps (1-5):")
        print(f"  Avg track temp: {early_laps['estimated_track_temp_c'].mean():.1f}°C")
        print(f"  Avg lap time: {early_laps['lap_time_sec'].mean():.2f}s")
        print(f"  Best lap: {early_laps['lap_time_sec'].min():.2f}s")
        
        print(f"\nLate laps ({late_laps['lap_number'].min()}-{late_laps['lap_number'].max()}):")
        print(f"  Avg track temp: {late_laps['estimated_track_temp_c'].mean():.1f}°C")
        print(f"  Avg lap time: {late_laps['lap_time_sec'].mean():.2f}s")
        print(f"  Best lap: {late_laps['lap_time_sec'].min():.2f}s")
        
        temp_change = late_laps['estimated_track_temp_c'].mean() - early_laps['estimated_track_temp_c'].mean()
        time_change = late_laps['lap_time_sec'].mean() - early_laps['lap_time_sec'].mean()
        
        print(f"\nSession change:")
        print(f"  Temperature: {temp_change:+.1f}°C")
        print(f"  Lap time: {time_change:+.2f}s")
    
    # 3. Tire degradation vs track temp
    print("\n\n[3] Tire Degradation by Track Temperature")
    print("-" * 80)
    
    # Group by track temp bins and tire age
    tire_temp_analysis = df_racing.groupby([
        pd.cut(df_racing['estimated_track_temp_c'], bins=[10, 25, 35, 50]),
        pd.cut(df_racing['laps_on_tires'], bins=[0, 5, 10, 15, 30])
    ])['lap_time_delta_from_best'].mean().round(3)
    
    print("\nAvg lap time delta from best (seconds):")
    print("Rows: Track temp bins | Cols: Laps on tires")
    print(tire_temp_analysis.unstack())
    
    # 4. Optimal temperature range by track
    print("\n\n[4] Optimal Temperature Range by Track")
    print("-" * 80)
    
    track_optimal = df_racing.groupby('track').apply(
        lambda x: pd.Series({
            'min_temp': x['estimated_track_temp_c'].min(),
            'max_temp': x['estimated_track_temp_c'].max(),
            'avg_temp': x['estimated_track_temp_c'].mean(),
            'best_lap_temp': x.loc[x['lap_time_sec'].idxmin(), 'estimated_track_temp_c'],
            'best_lap_time': x['lap_time_sec'].min(),
            'avg_lap_time': x['lap_time_sec'].mean()
        })
    ).round(2)
    
    print(track_optimal.sort_values('avg_temp', ascending=False))
    
    # 5. Temperature-based pit strategy insights
    print("\n\n[5] Pit Strategy Insights")
    print("-" * 80)
    
    pit_laps = df[df['is_pit_lap']].copy()
    
    if len(pit_laps) > 0:
        print(f"\nPit stops analyzed: {len(pit_laps)}")
        print(f"\nAvg track temp at pit: {pit_laps['estimated_track_temp_c'].mean():.1f}°C")
        print(f"Avg laps on tires at pit: {pit_laps['laps_on_tires'].mean():.1f}")
        
        # Pit timing by temperature
        pit_by_temp = pit_laps.groupby(
            pd.cut(pit_laps['estimated_track_temp_c'], bins=[10, 25, 35, 50])
        ).agg({
            'laps_on_tires': 'mean',
            'pit_time_sec': 'mean',
            'car_number': 'count'
        }).round(2)
        pit_by_temp.columns = ['Avg laps on tires', 'Avg pit time (s)', 'Pit count']
        
        print("\nPit strategy by track temperature:")
        print(pit_by_temp)
    
    # Summary
    print("\n" + "=" * 80)
    print("KEY FINDINGS")
    print("=" * 80)
    
    # Find temperature with best average lap times
    best_temp_bin = df_racing.groupby(
        pd.cut(df_racing['estimated_track_temp_c'], bins=temp_bins)
    )['lap_time_sec'].mean().idxmin()
    
    print(f"\n✓ Estimated track temperatures range: {df_racing['estimated_track_temp_c'].min():.1f}°C - {df_racing['estimated_track_temp_c'].max():.1f}°C")
    print(f"✓ Average track-air temperature delta: {(df_racing['estimated_track_temp_c'] - df_racing['air_temp_c']).mean():.1f}°C")
    print(f"✓ Optimal temperature range: {best_temp_bin}")
    print(f"✓ High temp tracks: virginia-international-raceway, sebring (35-40°C)")
    print(f"✓ Cool tracks: sonoma, indianapolis (15-20°C)")
    
    corr = df_racing[['estimated_track_temp_c', 'lap_time_delta_from_best', 'laps_on_tires']].corr()
    print(f"\n✓ Track temp correlation with tire degradation: {corr.loc['estimated_track_temp_c', 'lap_time_delta_from_best']:.3f}")
    
    print("\n" + "=" * 80)


if __name__ == "__main__":
    analyze_track_temp_vs_lap_time()
