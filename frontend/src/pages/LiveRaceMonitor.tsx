import React, { useState, useEffect } from 'react';
import { raceAPI, pollingManager } from '../services/api';
import type { LeaderboardEntry } from '../services/api';
import { LiveLeaderboard } from '../components/LiveLeaderboard';
import { RaceControlPanel } from '../components/RaceControlPanel';
import { MiniMap } from '../components/MiniMap';
import { RaceIncidents } from '../components/RaceIncidents';

export const LiveRaceMonitor: React.FC = () => {
  const [leaderboard, setLeaderboard] = useState<LeaderboardEntry[]>([]);
  const [lastUpdate, setLastUpdate] = useState<Date | null>(null);
  const [previousPositions, setPreviousPositions] = useState<Map<number, number>>(new Map());
  const [eventFeed, setEventFeed] = useState<Array<{ id: number; message: string; timestamp: Date; type: 'pit' | 'position' | 'fastest' }>>([]);
  const [showTooltip, setShowTooltip] = useState(true);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    // Start polling only if not already polling
    if (!pollingManager.isPolling('leaderboard')) {
      startPolling();
    }
    
    return () => {
      // Clean up on unmount
      pollingManager.stopAll();
    };
  }, []);

  const startPolling = () => {
    let previousTireAges = new Map<number, number>();
    
    pollingManager.startPolling('leaderboard', async () => {
      try {
        const data = await raceAPI.getLeaderboard();
        
        // Track position changes and generate events
        const newPositions = new Map<number, number>();
        const events: Array<{ id: number; message: string; timestamp: Date; type: 'pit' | 'position' | 'fastest' }> = [];
        
        data.forEach(entry => {
          const oldPosition = previousPositions.get(entry.car_number);
          const oldTireAge = previousTireAges.get(entry.car_number);
          newPositions.set(entry.car_number, entry.position);
          
          // Detect position changes (both up and down)
          if (oldPosition && oldPosition !== entry.position) {
            const change = oldPosition - entry.position;
            events.push({
              id: Date.now() + entry.car_number + Math.random(),
              message: change > 0 
                ? `${entry.driver} (#${entry.car_number}) gained ${change} position${change > 1 ? 's' : ''} → Now P${entry.position}`
                : `${entry.driver} (#${entry.car_number}) dropped ${Math.abs(change)} position${Math.abs(change) > 1 ? 's' : ''} → Now P${entry.position}`,
              timestamp: new Date(),
              type: 'position'
            });
          }
          
          // Detect pit stops - only when tire age decreases significantly
          if (oldTireAge !== undefined && entry.tire_age < oldTireAge - 5) {
            events.push({
              id: Date.now() + entry.car_number + 1000 + Math.random(),
              message: `🔧 ${entry.driver} (#${entry.car_number}) made a PIT STOP - Fresh tires installed!`,
              timestamp: new Date(),
              type: 'pit'
            });
          }
          
          // Track tire age for next iteration
          previousTireAges.set(entry.car_number, entry.tire_age);
        });
        
        setPreviousPositions(newPositions);
        setLeaderboard(data);
        setLastUpdate(new Date());
        setIsLoading(false);
        
        // Add new events to feed (keep last 15)
        if (events.length > 0) {
          setEventFeed(prev => [...events, ...prev].slice(0, 15));
        }
      } catch (error) {
        console.error('Failed to fetch leaderboard:', error);
        setIsLoading(false);
      }
    }, 1000); // Poll every 1 second
  };

  const handleRaceChange = () => {
    // No need to do anything - polling is already running
  };

  const [raceStatus, setRaceStatus] = useState<any>(null);

  // Subscribe to race status updates
  useEffect(() => {
    const statusInterval = setInterval(async () => {
      try {
        const status = await raceAPI.getRaceStatus();
        const wasPlaying = raceStatus?.status === 'playing';
        const isNowPlaying = status.status === 'playing';
        
        setRaceStatus(status);
        
        // Add initial event when race starts
        if (!wasPlaying && isNowPlaying && status.race_id) {
          setEventFeed([{
            id: Date.now(),
            message: `Race started: ${status.race_id.replace(/_/g, ' ').toUpperCase()}`,
            timestamp: new Date(),
            type: 'position'
          }]);
        }
      } catch (error) {
        console.error('Failed to fetch status:', error);
      }
    }, 1000);

    return () => clearInterval(statusInterval);
  }, [raceStatus]);

  const getProgressPercentage = () => {
    if (!raceStatus?.current_lap || !raceStatus?.total_laps) return 0;
    return Math.min((raceStatus.current_lap / raceStatus.total_laps) * 100, 100);
  };

  return (
    <div className="min-h-screen p-6" style={{ backgroundColor: '#0A0A0A' }}>
      {/* Onboarding Tooltip */}
      {showTooltip && !raceStatus?.race_id && (
        <div className="fixed top-20 right-6 z-50 max-w-sm p-4 rounded-lg shadow-lg animate-pulse-slow" style={{ backgroundColor: '#E60000', border: '2px solid #FF1A1A' }}>
          <div className="flex items-start gap-3">
            <span className="text-2xl">👋</span>
            <div>
              <h4 className="font-bold text-white mb-1">Welcome to Live Race Monitor!</h4>
              <p className="text-sm text-white mb-3">Load a race from the control panel to start viewing live telemetry data.</p>
              <button 
                onClick={() => setShowTooltip(false)}
                className="text-xs px-3 py-1 rounded font-semibold"
                style={{ backgroundColor: 'white', color: '#E60000' }}
              >
                Got it!
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Header */}
      <div className="mb-6">
        <div className="flex items-center justify-between mb-3">
          <h1 className="text-4xl font-bold font-racing flex items-center gap-3" style={{ color: '#E60000' }}>
            <span className="text-5xl">🏁</span>
            LIVE RACE MONITOR
          </h1>
          
          {/* Demo Mode Badge */}
          <div className="flex items-center gap-3">
            {raceStatus?.status === 'playing' && (
              <div className="flex items-center gap-2 px-4 py-2 rounded-lg" style={{ backgroundColor: '#E60000', boxShadow: '0 0 20px rgba(230, 0, 0, 0.5)' }}>
                <div className="w-2 h-2 rounded-full animate-pulse" style={{ backgroundColor: '#00FF00' }} />
                <span className="font-bold text-white text-sm">LIVE DEMO</span>
              </div>
            )}
            <div className="px-3 py-1 rounded border" style={{ backgroundColor: '#1A1A1A', borderColor: '#4D4D4D' }}>
              <span className="text-xs font-mono" style={{ color: '#B3B3B3' }}>SIMULATED DATA • SAMPLE DRIVER NAMES</span>
            </div>
          </div>
        </div>

        {/* Race Progress Bar */}
        {raceStatus?.race_id && (
          <div className="mb-3">
            <div className="flex items-center justify-between mb-1">
              <span className="text-sm font-semibold" style={{ color: '#F5F5F5' }}>
                Lap {raceStatus.current_lap || 0} / {raceStatus.total_laps || 0}
              </span>
              <span className="text-xs font-mono" style={{ color: '#B3B3B3' }}>
                {getProgressPercentage().toFixed(0)}% Complete • {raceStatus.speed_multiplier}x Speed
              </span>
            </div>
            <div className="w-full h-2 rounded-full overflow-hidden" style={{ backgroundColor: '#2A2A2A' }}>
              <div 
                className="h-full transition-all duration-500"
                style={{ 
                  width: `${getProgressPercentage()}%`,
                  backgroundColor: '#E60000',
                  boxShadow: '0 0 10px rgba(230, 0, 0, 0.5)'
                }}
              />
            </div>
          </div>
        )}

        {lastUpdate && (
          <p className="text-sm font-mono" style={{ color: '#B3B3B3' }}>
            Last Update: {lastUpdate.toLocaleTimeString()}
          </p>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column - Race Control */}
        <div className="lg:col-span-1 space-y-6">
          <RaceControlPanel onRaceChange={handleRaceChange} />
          
          {/* Live Event Feed */}
          <div className="racing-card">
            <div className="flex items-center gap-2 mb-3">
              <span className="text-2xl">📡</span>
              <h3 className="text-lg font-bold font-racing" style={{ color: '#E60000' }}>LIVE EVENT FEED</h3>
            </div>
            {isLoading ? (
              <div className="flex items-center justify-center py-8">
                <div className="text-center">
                  <div className="text-4xl mb-2 animate-spin-slow">⚙️</div>
                  <p className="text-sm" style={{ color: '#B3B3B3' }}>Loading events...</p>
                </div>
              </div>
            ) : eventFeed.length === 0 ? (
              <div className="text-center py-8">
                <span className="text-4xl">🏎️</span>
                <p className="text-sm mt-2" style={{ color: '#B3B3B3' }}>No events yet. Load a race to start!</p>
              </div>
            ) : (
              <div className="space-y-2 max-h-64 overflow-y-auto" style={{ scrollbarWidth: 'thin', scrollbarColor: '#E60000 #1A1A1A' }}>
                {eventFeed.map(event => (
                  <div 
                    key={event.id} 
                    className="p-2 rounded border-l-2 flex items-start gap-2"
                    style={{ 
                      backgroundColor: '#2A2A2A',
                      borderLeftColor: event.type === 'pit' ? '#FFD700' : event.type === 'fastest' ? '#00FF00' : '#0066FF'
                    }}
                  >
                    <span className="text-sm">
                      {event.type === 'pit' ? '🔧' : event.type === 'fastest' ? '⚡' : '🔺'}
                    </span>
                    <div className="flex-1">
                      <p className="text-xs" style={{ color: '#F5F5F5' }}>{event.message}</p>
                      <p className="text-xs font-mono" style={{ color: '#B3B3B3' }}>{event.timestamp.toLocaleTimeString()}</p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
          
          {/* How It Works Card */}
          <div className="racing-card">
            <div className="flex items-center gap-2 mb-3">
              <span className="text-2xl">ℹ️</span>
              <h3 className="text-lg font-bold font-racing" style={{ color: '#E60000' }}>HOW IT WORKS</h3>
            </div>
            <div className="space-y-3 text-sm" style={{ color: '#B3B3B3' }}>
              <div className="flex items-start gap-2">
                <span style={{ color: '#E60000' }}>1.</span>
                <div>
                  <strong style={{ color: '#F5F5F5' }}>Historical Data Replay:</strong> Real race data from Toyota GR Cup races is being replayed in real-time.
                </div>
              </div>
              <div className="flex items-start gap-2">
                <span style={{ color: '#E60000' }}>2.</span>
                <div>
                  <strong style={{ color: '#F5F5F5' }}>ML-Powered Predictions:</strong> Machine learning models analyze tire wear, fuel levels, and lap times to predict optimal pit stop windows.
                </div>
              </div>
              <div className="flex items-start gap-2">
                <span style={{ color: '#E60000' }}>3.</span>
                <div>
                  <strong style={{ color: '#F5F5F5' }}>Live Updates:</strong> Dashboard polls the API every second to display real-time race positions, lap times, and strategy recommendations.
                </div>
              </div>
              <div className="mt-4 p-3 rounded" style={{ backgroundColor: '#2A2A2A', borderLeft: '3px solid #E60000' }}>
                <p className="text-xs" style={{ color: '#FFD700' }}>
                  <strong>💡 Tip:</strong> Use the speed multiplier (1-10x) to see the entire race faster!
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column - Leaderboard */}
        <div className="lg:col-span-2 space-y-6">
          <LiveLeaderboard leaderboard={leaderboard} previousPositions={previousPositions} />
          
          {/* Mini Map and Incidents Row */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <MiniMap 
              leaderboard={leaderboard} 
              trackName={raceStatus?.race_id || 'default'} 
            />
            <RaceIncidents 
              currentLap={raceStatus?.current_lap || 0}
              leaderboard={leaderboard}
            />
          </div>
        </div>
      </div>
    </div>
  );
};
