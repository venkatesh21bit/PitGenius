"""
Race replay engine for simulating real-time race progression.

Streams lap-by-lap data to simulate live race conditions for testing
the pit strategy prediction API.
"""
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, List, Optional, Any
import time
from datetime import datetime, timedelta
import threading
import json


class RaceReplayEngine:
    """
    Simulates real-time race progression by streaming historical data.
    
    Features:
    - Lap-by-lap event streaming
    - Configurable replay speed (1x, 2x, 10x, etc.)
    - Support for multiple simultaneous races
    - Event callbacks for integration
    """
    
    def __init__(self, data_path: Path, speed_multiplier: float = 1.0):
        """
        Initialize replay engine.
        
        Args:
            data_path: Path to features_engineered.parquet
            speed_multiplier: Replay speed (1.0 = real-time, 2.0 = 2x speed)
        """
        self.data_path = data_path
        self.speed_multiplier = speed_multiplier
        
        # Load data
        print(f"Loading race data from: {data_path}")
        self.df_all = pd.read_parquet(data_path)
        
        # Race state
        self.current_race_id: Optional[str] = None
        self.current_lap: int = 0
        self.is_playing: bool = False
        self.is_paused: bool = False
        
        # Current race data
        self.df_race: Optional[pd.DataFrame] = None
        self.total_laps: int = 0
        
        # Event listeners
        self.event_callbacks = []
        
        # Replay thread
        self.replay_thread: Optional[threading.Thread] = None
        
        print(f"Loaded {len(self.df_all):,} laps from {self.df_all['track'].nunique()} tracks")
    
    def get_available_races(self) -> List[Dict[str, Any]]:
        """Get list of available races for replay."""
        races = []
        
        for track in self.df_all['track'].unique():
            track_data = self.df_all[self.df_all['track'] == track]
            
            for race in track_data['race'].unique():
                race_data = track_data[track_data['race'] == race]
                
                races.append({
                    'race_id': f"{track}_{race}",
                    'track': str(track),
                    'race': str(race),
                    'total_laps': int(race_data['lap_number'].max()),
                    'cars': int(race_data['car_number'].nunique()),
                    'total_events': int(len(race_data))
                })
        
        return sorted(races, key=lambda x: x['race_id'])
    
    def load_race(self, race_id: str) -> Dict[str, Any]:
        """
        Load a specific race for replay.
        
        Args:
            race_id: Race identifier (e.g., "barber-motorsports-park_R1")
        
        Returns:
            Race metadata
        """
        parts = race_id.rsplit('_', 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid race_id format: {race_id}")
        
        track, race = parts
        
        # Filter data
        self.df_race = self.df_all[
            (self.df_all['track'] == track) & 
            (self.df_all['race'] == race)
        ].copy()
        
        if len(self.df_race) == 0:
            raise ValueError(f"No data found for race: {race_id}")
        
        # Sort by lap number
        self.df_race = self.df_race.sort_values(['lap_number', 'car_number'])
        
        # Initialize state
        self.current_race_id = race_id
        self.current_lap = 0
        self.total_laps = int(self.df_race['lap_number'].max())
        self.is_playing = False
        self.is_paused = False
        
        metadata = {
            'race_id': race_id,
            'track': track,
            'race': race,
            'total_laps': self.total_laps,
            'cars': self.df_race['car_number'].nunique(),
            'total_events': len(self.df_race),
            'car_numbers': sorted(self.df_race['car_number'].unique().tolist())
        }
        
        print(f"Loaded race: {race_id}")
        print(f"  Track: {track}")
        print(f"  Total laps: {self.total_laps}")
        print(f"  Cars: {metadata['cars']}")
        
        return metadata
    
    def get_lap_data(self, lap_number: int) -> List[Dict[str, Any]]:
        """
        Get all car data for a specific lap.
        
        Args:
            lap_number: Lap number to retrieve
        
        Returns:
            List of car states for that lap
        """
        if self.df_race is None:
            raise RuntimeError("No race loaded. Call load_race() first.")
        
        lap_data = self.df_race[self.df_race['lap_number'] == lap_number]
        
        events = []
        for _, row in lap_data.iterrows():
            event = {
                'lap_number': int(row['lap_number']),
                'car_number': int(row['car_number']),
                'lap_time_sec': float(row['lap_time_sec']) if pd.notna(row['lap_time_sec']) else None,
                'position': int(row['position']) if pd.notna(row['position']) else None,
                'tire_age_laps': int(row['tire_age_laps']) if pd.notna(row['tire_age_laps']) else 0,
                'stint_number': int(row['stint_number']) if pd.notna(row['stint_number']) else 0,
                'gap_to_leader': float(row['gap_to_leader']) if pd.notna(row['gap_to_leader']) else None,
                'pit_label': bool(row['pit_label']) if pd.notna(row['pit_label']) else False,
                'estimated_fuel_laps': float(row['estimated_fuel_laps']) if pd.notna(row['estimated_fuel_laps']) else None,
                'estimated_track_temp_c': float(row['estimated_track_temp_c']) if pd.notna(row['estimated_track_temp_c']) else None,
                'degradation_rate': float(row['degradation_rate']) if pd.notna(row['degradation_rate']) else None,
                # Full row for predictions
                '_full_data': row.to_dict()
            }
            events.append(event)
        
        return events
    
    def get_vehicle_state(self, car_number: int, up_to_lap: Optional[int] = None) -> Dict[str, Any]:
        """
        Get current state for a specific vehicle.
        
        Args:
            car_number: Car number
            up_to_lap: Lap number to get state at (None = current lap)
        
        Returns:
            Vehicle state dictionary
        """
        if self.df_race is None:
            raise RuntimeError("No race loaded. Call load_race() first.")
        
        lap = up_to_lap if up_to_lap is not None else self.current_lap
        
        car_data = self.df_race[
            (self.df_race['car_number'] == car_number) & 
            (self.df_race['lap_number'] == lap)
        ]
        
        if len(car_data) == 0:
            return None
        
        row = car_data.iloc[0]
        
        # Get history (last 5 laps)
        history = self.df_race[
            (self.df_race['car_number'] == car_number) & 
            (self.df_race['lap_number'] <= lap) &
            (self.df_race['lap_number'] > lap - 5)
        ].sort_values('lap_number')
        
        lap_times = history['lap_time_sec'].tolist()
        
        return {
            'car_number': int(car_number),
            'current_lap': int(lap),
            'position': int(row['position']) if pd.notna(row['position']) else None,
            'tire_age_laps': int(row['tire_age_laps']) if pd.notna(row['tire_age_laps']) else 0,
            'stint_number': int(row['stint_number']) if pd.notna(row['stint_number']) else 0,
            'gap_to_leader': float(row['gap_to_leader']) if pd.notna(row['gap_to_leader']) else None,
            'estimated_fuel_laps': float(row['estimated_fuel_laps']) if pd.notna(row['estimated_fuel_laps']) else None,
            'estimated_track_temp_c': float(row['estimated_track_temp_c']) if pd.notna(row['estimated_track_temp_c']) else None,
            'degradation_rate': float(row['degradation_rate']) if pd.notna(row['degradation_rate']) else None,
            'recent_lap_times': lap_times,
            'in_pit': bool(row['pit_label']) if pd.notna(row['pit_label']) else False,
            '_full_features': row.to_dict()
        }
    
    def add_event_listener(self, callback):
        """Add callback function to be called on each lap event."""
        self.event_callbacks.append(callback)
    
    def _emit_event(self, event_type: str, data: Dict[str, Any]):
        """Emit event to all listeners."""
        event = {
            'type': event_type,
            'timestamp': datetime.now().isoformat(),
            'race_id': self.current_race_id,
            'lap': self.current_lap,
            'data': data
        }
        
        for callback in self.event_callbacks:
            try:
                callback(event)
            except Exception as e:
                print(f"Error in event callback: {e}")
    
    def play(self, start_lap: int = 1, end_lap: Optional[int] = None):
        """
        Start replaying the race.
        
        Args:
            start_lap: Lap to start from
            end_lap: Lap to end at (None = race end)
        """
        if self.df_race is None:
            raise RuntimeError("No race loaded. Call load_race() first.")
        
        self.current_lap = start_lap
        self.is_playing = True
        self.is_paused = False
        
        end = end_lap if end_lap is not None else self.total_laps
        
        # Run in separate thread
        self.replay_thread = threading.Thread(
            target=self._replay_loop,
            args=(start_lap, end),
            daemon=True
        )
        self.replay_thread.start()
        
        print(f"Started replay from lap {start_lap} to {end}")
    
    def _replay_loop(self, start_lap: int, end_lap: int):
        """Internal replay loop (runs in separate thread)."""
        for lap in range(start_lap, end_lap + 1):
            if not self.is_playing:
                break
            
            while self.is_paused:
                time.sleep(0.1)
                if not self.is_playing:
                    return
            
            self.current_lap = lap
            
            # Get lap data
            lap_events = self.get_lap_data(lap)
            
            # Emit lap start event
            self._emit_event('lap_start', {
                'lap_number': lap,
                'total_laps': self.total_laps
            })
            
            # Emit events for each car
            for event in lap_events:
                self._emit_event('car_update', event)
            
            # Emit lap complete event
            self._emit_event('lap_complete', {
                'lap_number': lap,
                'cars_updated': len(lap_events)
            })
            
            # Calculate sleep time (simulate real lap time)
            if lap < self.total_laps:
                # Average lap time for this lap (in seconds)
                avg_lap_time = np.mean([e['lap_time_sec'] for e in lap_events if e['lap_time_sec']])
                sleep_time = avg_lap_time / self.speed_multiplier
                
                # Cap sleep at 10 seconds max
                sleep_time = min(sleep_time, 10.0)
                
                time.sleep(sleep_time)
        
        self.is_playing = False
        self._emit_event('race_complete', {
            'total_laps': self.total_laps,
            'final_lap': self.current_lap
        })
        
        print(f"Replay complete: {self.current_lap} laps")
    
    def pause(self):
        """Pause the replay."""
        self.is_paused = True
        print("Replay paused")
    
    def resume(self):
        """Resume the replay."""
        self.is_paused = False
        print("Replay resumed")
    
    def stop(self):
        """Stop the replay."""
        self.is_playing = False
        self.is_paused = False
        print("Replay stopped")
    
    def get_race_status(self) -> Dict[str, Any]:
        """Get current race status."""
        if self.current_race_id is None:
            return {
                'status': 'no_race_loaded',
                'race_id': None,
                'current_lap': 0,
                'total_laps': 0,
                'progress': 0.0,
                'speed_multiplier': self.speed_multiplier
            }
        
        return {
            'status': 'playing' if self.is_playing else ('paused' if self.is_paused else 'stopped'),
            'race_id': self.current_race_id,
            'current_lap': self.current_lap,
            'total_laps': self.total_laps,
            'progress': (self.current_lap / self.total_laps * 100) if self.total_laps > 0 else 0.0,
            'speed_multiplier': self.speed_multiplier
        }


def main():
    """Test the replay engine."""
    data_path = Path(r"c:\Users\91902\Documents\Other_Projects\Toyoto_hack_the_track\data\clean\features_engineered.parquet")
    
    print("=" * 80)
    print("RACE REPLAY ENGINE TEST")
    print("=" * 80)
    
    # Initialize engine
    engine = RaceReplayEngine(data_path, speed_multiplier=10.0)
    
    # List available races
    print("\nAvailable races:")
    races = engine.get_available_races()
    for i, race in enumerate(races[:5], 1):
        print(f"  {i}. {race['race_id']}: {race['total_laps']} laps, {race['cars']} cars")
    
    # Load first race
    print(f"\nLoading race: {races[0]['race_id']}")
    metadata = engine.load_race(races[0]['race_id'])
    print(f"  Cars: {metadata['car_numbers'][:10]}...")
    
    # Add event listener
    event_count = {'count': 0}
    
    def event_handler(event):
        event_count['count'] += 1
        if event['type'] == 'lap_complete':
            print(f"  Lap {event['lap']}/{metadata['total_laps']} complete - {event['data']['cars_updated']} cars updated")
    
    engine.add_event_listener(event_handler)
    
    # Test getting lap data
    print(f"\nLap 1 data:")
    lap1_data = engine.get_lap_data(1)
    print(f"  {len(lap1_data)} cars on track")
    print(f"  Sample: Car #{lap1_data[0]['car_number']}, Lap time: {lap1_data[0]['lap_time_sec']:.2f}s")
    
    # Test vehicle state
    test_car = metadata['car_numbers'][0]
    print(f"\nVehicle state (Car #{test_car}, Lap 5):")
    vehicle = engine.get_vehicle_state(test_car, up_to_lap=5)
    print(f"  Position: {vehicle['position']}")
    print(f"  Tire age: {vehicle['tire_age_laps']} laps")
    print(f"  Fuel remaining: {vehicle['estimated_fuel_laps']:.1f} laps")
    
    # Play first 3 laps
    print(f"\nPlaying first 3 laps (10x speed)...")
    engine.play(start_lap=1, end_lap=3)
    
    # Wait for completion
    time.sleep(5)
    
    print(f"\nTotal events emitted: {event_count['count']}")
    
    # Status
    status = engine.get_race_status()
    print(f"\nRace status: {status}")
    
    print("\n" + "=" * 80)
    print("REPLAY ENGINE TEST COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    main()
