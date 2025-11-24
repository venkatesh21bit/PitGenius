"""
Validate and explore engineered features.

Quick data quality checks and sample analysis.
"""
import pandas as pd
import numpy as np
from pathlib import Path


def main():
    data_path = Path(r"c:\Users\91902\Documents\Other_Projects\Toyoto_hack_the_track\data\clean\features_engineered.parquet")
    
    print("=" * 80)
    print("FEATURE VALIDATION")
    print("=" * 80)
    
    # Load features
    df = pd.read_parquet(data_path)
    print(f"\nLoaded: {len(df):,} rows, {len(df.columns)} columns")
    
    # Check target distribution
    print("\n" + "=" * 80)
    print("TARGET DISTRIBUTION")
    print("=" * 80)
    
    for target in ['pit_label', 'will_pit_next_lap', 'will_pit_within_3_laps']:
        if target in df.columns:
            pos = df[target].sum()
            pct = pos / len(df) * 100
            print(f"\n{target}:")
            print(f"  Positive: {pos:,} ({pct:.2f}%)")
            print(f"  Negative: {(~df[target]).sum():,} ({100-pct:.2f}%)")
    
    # Check key feature statistics
    print("\n" + "=" * 80)
    print("KEY FEATURE STATISTICS")
    print("=" * 80)
    
    key_features = [
        'tire_age_laps', 'lap_time_delta', 'degradation_rate',
        'estimated_track_temp_c', 'estimated_fuel_laps',
        'pct_field_pitted', 'gap_to_leader'
    ]
    
    available = [f for f in key_features if f in df.columns]
    
    for feat in available:
        vals = df[feat].dropna()
        print(f"\n{feat}:")
        print(f"  Count: {len(vals):,}")
        print(f"  Mean: {vals.mean():.2f}")
        print(f"  Std: {vals.std():.2f}")
        print(f"  Min: {vals.min():.2f}")
        print(f"  Max: {vals.max():.2f}")
        print(f"  Missing: {df[feat].isna().sum():,} ({df[feat].isna().sum()/len(df)*100:.1f}%)")
    
    # Check missing data by column
    print("\n" + "=" * 80)
    print("MISSING DATA ANALYSIS")
    print("=" * 80)
    
    missing = df.isna().sum()
    missing_pct = (missing / len(df) * 100).round(2)
    missing_df = pd.DataFrame({
        'column': missing.index,
        'missing_count': missing.values,
        'missing_pct': missing_pct.values
    })
    
    # Filter to columns with any missing data
    missing_df = missing_df[missing_df['missing_count'] > 0].sort_values('missing_pct', ascending=False)
    
    if len(missing_df) > 0:
        print(f"\n{len(missing_df)} columns have missing data:")
        print(missing_df.to_string(index=False))
    else:
        print("\n[OK] No missing data!")
    
    # Sample pit prediction scenarios
    print("\n" + "=" * 80)
    print("SAMPLE PIT PREDICTION SCENARIOS")
    print("=" * 80)
    
    # Find laps right before pit
    pit_scenarios = df[df['will_pit_next_lap'] == True].head(5)
    
    if len(pit_scenarios) > 0:
        print(f"\nShowing 5 laps where car pits NEXT lap:")
        
        display_cols = [
            'track', 'race', 'car_number', 'lap_number',
            'tire_age_laps', 'lap_time_delta', 'degradation_rate',
            'estimated_fuel_laps', 'pct_field_pitted'
        ]
        
        available_cols = [c for c in display_cols if c in df.columns]
        print(pit_scenarios[available_cols].to_string(index=False))
    
    # Track distribution
    print("\n" + "=" * 80)
    print("TRACK DISTRIBUTION")
    print("=" * 80)
    
    if 'track' in df.columns:
        track_dist = df.groupby('track').agg({
            'lap_number': 'count',
            'pit_label': 'sum',
            'will_pit_within_3_laps': 'sum'
        }).rename(columns={
            'lap_number': 'total_laps',
            'pit_label': 'pit_stops',
            'will_pit_within_3_laps': 'pit_windows'
        })
        
        track_dist['pit_rate'] = (track_dist['pit_stops'] / track_dist['total_laps'] * 100).round(2)
        
        print(track_dist.to_string())
    
    # Feature correlation with target
    print("\n" + "=" * 80)
    print("FEATURE CORRELATION WITH TARGET")
    print("=" * 80)
    
    if 'will_pit_within_3_laps' in df.columns:
        target = df['will_pit_within_3_laps'].astype(int)
        
        corr_features = [
            'tire_age_laps', 'lap_time_delta', 'degradation_rate',
            'consecutive_slow_laps', 'estimated_fuel_laps',
            'pct_field_pitted', 'stint_vs_typical'
        ]
        
        available_corr = [f for f in corr_features if f in df.columns]
        
        correlations = []
        for feat in available_corr:
            corr = df[feat].corr(target)
            correlations.append((feat, corr))
        
        correlations.sort(key=lambda x: abs(x[1]), reverse=True)
        
        print("\nTop correlations with will_pit_within_3_laps:")
        for feat, corr in correlations:
            print(f"  {feat:30s}: {corr:+.4f}")
    
    print("\n" + "=" * 80)
    print("VALIDATION COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()
