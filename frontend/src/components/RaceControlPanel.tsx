import React, { useState, useEffect } from 'react';
import { raceAPI, pollingManager } from '../services/api';
import type { RaceStatus, AvailableRace } from '../services/api';
import { StatusIndicator } from './Gauges';

interface RaceControlPanelProps {
  onRaceChange?: () => void;
}

export const RaceControlPanel: React.FC<RaceControlPanelProps> = ({ onRaceChange }) => {
  const [raceStatus, setRaceStatus] = useState<RaceStatus | null>(null);
  const [availableRaces, setAvailableRaces] = useState<AvailableRace[]>([]);
  const [selectedRace, setSelectedRace] = useState<string>('');
  const [speedMultiplier, setSpeedMultiplier] = useState<number>(1);
  const [loading, setLoading] = useState(false);
  const [loadingRaces, setLoadingRaces] = useState(true);

  // Featured races with descriptions
  const featuredRaces = [
    { id: 'barber-motorsports-park_R1', name: 'Barber Motorsports Park - Race 1', icon: '🏁', description: 'Technical track with elevation changes' },
    { id: 'indianapolis_R1', name: 'Indianapolis Motor Speedway - Race 1', icon: '🏎️', description: 'Legendary Brickyard circuit' },
    { id: 'barber-motorsports-park_R2', name: 'Barber Motorsports Park - Race 2', icon: '🏁', description: 'Second race at Barber' },
  ];

  useEffect(() => {
    loadAvailableRaces();
    
    // Start polling only if not already polling
    if (!pollingManager.isPolling('raceStatus')) {
      startStatusPolling();
    }
    
    return () => {
      // Don't stop polling on unmount - let it run for the whole app
      // pollingManager.stopPolling('raceStatus');
    };
  }, []);

  const startStatusPolling = () => {
    pollingManager.startPolling('raceStatus', async () => {
      try {
        const status = await raceAPI.getRaceStatus();
        setRaceStatus(status);
      } catch (error) {
        console.error('Failed to fetch race status:', error);
      }
    }, 1000); // Poll every 1 second
  };

  const loadAvailableRaces = async () => {
    setLoadingRaces(true);
    try {
      const races = await raceAPI.getAvailableRaces();
      setAvailableRaces(races);
      if (races.length > 0 && !selectedRace) {
        setSelectedRace(races[0].race_id);
      }
    } catch (error) {
      console.error('Failed to load races:', error);
    } finally {
      setLoadingRaces(false);
    }
  };

  const handleLoadRace = async () => {
    if (!selectedRace) return;
    setLoading(true);
    try {
      await raceAPI.loadRace(selectedRace, speedMultiplier);
      onRaceChange?.();
    } catch (error) {
      console.error('Failed to load race:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleControl = async (action: 'play' | 'pause' | 'resume' | 'stop') => {
    setLoading(true);
    try {
      await raceAPI.controlRace(action);
      if (action === 'play') {
        onRaceChange?.();
      }
    } catch (error) {
      console.error(`Failed to ${action} race:`, error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusType = (): 'live' | 'paused' | 'stopped' | 'idle' => {
    if (!raceStatus) return 'idle';
    if (raceStatus.status === 'playing') return 'live';
    if (raceStatus.status === 'paused') return 'paused';
    if (raceStatus.status === 'stopped') return 'stopped';
    return 'idle';
  };

  return (
    <div className="racing-card">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-bold font-racing" style={{ color: '#E60000' }}>RACE CONTROL</h2>
        <StatusIndicator status={getStatusType()} />
      </div>

      {/* Race Selection */}
      <div className="mb-4">
        <label className="block text-sm font-semibold mb-2" style={{ color: '#B3B3B3' }}>SELECT RACE</label>
        
        {loadingRaces ? (
          <div className="flex items-center justify-center py-4">
            <div className="text-center">
              <div className="text-2xl mb-1 animate-spin-slow">⚙️</div>
              <p className="text-xs" style={{ color: '#B3B3B3' }}>Loading races...</p>
            </div>
          </div>
        ) : (
          <>
            {/* Featured Races Quick Select */}
            <div className="grid grid-cols-1 gap-2 mb-3">
              {featuredRaces.map((race) => {
                const isAvailable = availableRaces.some(r => r.race_id === race.id);
                const isSelected = selectedRace === race.id;
                return isAvailable ? (
                  <button
                    key={race.id}
                    onClick={() => setSelectedRace(race.id)}
                    disabled={loading || raceStatus?.status === 'playing'}
                    className="p-3 rounded-lg border-2 transition-all text-left"
                    style={isSelected
                      ? { backgroundColor: '#E60000', borderColor: '#FF1A1A', boxShadow: '0 0 15px rgba(230, 0, 0, 0.5)' }
                      : { backgroundColor: '#2A2A2A', borderColor: '#4D4D4D' }
                    }
                  >
                    <div className="flex items-center gap-2">
                      <span className="text-2xl">{race.icon}</span>
                      <div className="flex-1">
                        <div className="font-bold text-sm" style={{ color: isSelected ? 'white' : '#F5F5F5' }}>{race.name}</div>
                        <div className="text-xs" style={{ color: isSelected ? '#FFD700' : '#B3B3B3' }}>{race.description}</div>
                      </div>
                      {isSelected && <span className="text-lg">✓</span>}
                    </div>
                  </button>
                ) : null;
              })}
            </div>

            {/* Fallback Dropdown for All Races */}
            <select
              value={selectedRace}
              onChange={(e) => setSelectedRace(e.target.value)}
              className="racing-input w-full"
              disabled={loading || raceStatus?.status === 'playing'}
            >
              {availableRaces.map((race) => (
                <option key={race.race_id} value={race.race_id}>
                  {race.track.replace(/-/g, ' ').toUpperCase()} - Race {race.race_number}
                </option>
              ))}
            </select>
          </>
        )}
      </div>

      {/* Speed Multiplier */}
      <div className="mb-4">
        <label className="block text-sm font-semibold mb-2" style={{ color: '#B3B3B3' }}>SPEED MULTIPLIER</label>
        <div className="flex items-center gap-2">
          <input
            type="range"
            min="1"
            max="10"
            step="1"
            value={speedMultiplier}
            onChange={(e) => setSpeedMultiplier(Number(e.target.value))}
            className="flex-1"
            disabled={loading || raceStatus?.status === 'playing'}
          />
          <span className="font-mono font-bold w-12 text-center" style={{ color: '#E60000' }}>{speedMultiplier}x</span>
        </div>
      </div>

      {/* Load Race Button */}
      <button
        onClick={handleLoadRace}
        disabled={loading || raceStatus?.status === 'playing'}
        className="racing-button w-full mb-4"
      >
        {loading ? (
          <span className="flex items-center justify-center gap-2">
            <span className="animate-spin-slow">⚙️</span>
            LOADING RACE...
          </span>
        ) : 'LOAD RACE'}
      </button>

      {/* Race Info */}
      {raceStatus?.race_id && (
        <div className="mb-4 p-3 rounded border" style={{ backgroundColor: '#2A2A2A', borderColor: '#4D4D4D' }}>
          <div className="grid grid-cols-2 gap-2 text-sm font-mono">
            <div>
              <span style={{ color: '#B3B3B3' }}>Current Lap:</span>
              <span className="ml-2 font-bold" style={{ color: '#E60000' }}>{raceStatus.current_lap || 0}</span>
            </div>
            <div>
              <span style={{ color: '#B3B3B3' }}>Total Laps:</span>
              <span className="ml-2 font-bold" style={{ color: '#F5F5F5' }}>{raceStatus.total_laps || 0}</span>
            </div>
            <div className="col-span-2">
              <span style={{ color: '#B3B3B3' }}>Track:</span>
              <span className="ml-2 font-bold" style={{ color: '#F5F5F5' }}>{raceStatus.race_id?.split('_')[0].replace(/-/g, ' ').toUpperCase()}</span>
            </div>
          </div>
        </div>
      )}

      {/* Playback Controls */}
      <div className="grid grid-cols-3 gap-2">
        <button
          onClick={() => handleControl(raceStatus?.status === 'paused' ? 'resume' : 'play')}
          disabled={loading || !raceStatus?.race_id || raceStatus.status === 'playing'}
          className="racing-button-secondary"
        >
          {raceStatus?.status === 'paused' ? '▶ RESUME' : '▶ PLAY'}
        </button>
        <button
          onClick={() => handleControl('pause')}
          disabled={loading || raceStatus?.status !== 'playing'}
          className="racing-button-secondary"
        >
          ⏸ PAUSE
        </button>
        <button
          onClick={() => handleControl('stop')}
          disabled={loading || raceStatus?.status === 'idle' || raceStatus?.status === 'stopped'}
          className="racing-button-secondary"
        >
          ⏹ STOP
        </button>
      </div>
    </div>
  );
};
