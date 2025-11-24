import React from 'react';
import type { LeaderboardEntry } from '../services/api';
import { PositionBadge, TireGauge, FuelGauge } from './Gauges';

interface LiveLeaderboardProps {
  leaderboard: LeaderboardEntry[];
  previousPositions?: Map<number, number>;
}

export const LiveLeaderboard: React.FC<LiveLeaderboardProps> = ({ leaderboard, previousPositions }) => {
  const getPositionChange = (carNumber: number, currentPosition: number) => {
    if (!previousPositions || !previousPositions.has(carNumber)) return null;
    const prevPosition = previousPositions.get(carNumber)!;
    const change = prevPosition - currentPosition; // Positive = gained positions
    if (change === 0) return null;
    return change;
  };
  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = (seconds % 60).toFixed(3);
    return `${mins}:${secs.padStart(6, '0')}`;
  };

  const formatGap = (gap: string) => {
    if (gap === 'LEADER' || gap === '0.000') return '—';
    return `+${gap}`;
  };

  return (
    <div className="racing-card">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-2xl font-bold font-racing flex items-center gap-2" style={{ color: '#E60000' }}>
          <span className="text-3xl">🏁</span>
          LIVE LEADERBOARD
        </h2>
        <div className="text-xs font-mono px-3 py-1 rounded" style={{ backgroundColor: '#2A2A2A', color: '#FFD700' }}>
          {leaderboard.length} DRIVERS
        </div>
      </div>

      <div className="space-y-2 max-h-[600px] overflow-y-auto">
        {leaderboard.map((entry) => {
          const posChange = getPositionChange(entry.car_number, entry.position);
          return (
            <div
              key={entry.car_number}
              className="rounded-lg p-3 transition-all duration-200"
              style={{
                backgroundColor: '#2A2A2A',
                border: '1px solid #4D4D4D'
              }}
              onMouseEnter={(e) => e.currentTarget.style.borderColor = '#E60000'}
              onMouseLeave={(e) => e.currentTarget.style.borderColor = '#4D4D4D'}
            >
              <div className="flex items-center gap-3">
                {/* Position with change indicator */}
                <div className="relative">
                  <PositionBadge position={entry.position} size="md" />
                  {posChange !== null && (
                    <div 
                      className="absolute -top-2 -right-2 w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold shadow-lg"
                      style={{
                        backgroundColor: posChange > 0 ? '#00FF00' : '#E60000',
                        color: '#0A0A0A'
                      }}
                    >
                      {posChange > 0 ? '↑' : '↓'}
                    </div>
                  )}
                </div>

              {/* Driver Info */}
              <div className="flex-1">
                <div className="flex items-center gap-2 mb-1">
                  <span className="font-bold text-lg" style={{ color: '#F5F5F5' }}>{entry.driver}</span>
                  <span className="font-mono text-sm" style={{ color: '#B3B3B3' }}>#{entry.car_number}</span>
                  
                  {/* Pit Stop Indicator */}
                  {entry.tire_age <= 2 && (
                    <div 
                      className="flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-bold animate-pulse"
                      style={{ backgroundColor: '#FFD700', color: '#0A0A0A' }}
                    >
                      <span>🔧</span>
                      <span>FRESH TIRES</span>
                    </div>
                  )}
                </div>
                <div className="grid grid-cols-3 gap-2 text-xs font-mono">
                  <div>
                    <span style={{ color: '#B3B3B3' }}>LAP:</span>
                    <span className="ml-1 font-bold" style={{ color: '#F5F5F5' }}>{entry.lap_number}</span>
                  </div>
                  <div>
                    <span style={{ color: '#B3B3B3' }}>LAST:</span>
                    <span className="ml-1" style={{ color: '#F5F5F5' }}>{formatTime(entry.last_lap_time)}</span>
                  </div>
                  <div>
                    <span style={{ color: '#B3B3B3' }}>BEST:</span>
                    <span className="ml-1" style={{ color: '#00FF00' }}>{formatTime(entry.best_lap)}</span>
                  </div>
                </div>
                <div className="mt-1 text-xs font-mono" style={{ color: '#B3B3B3' }}>
                  GAP: <span style={{ color: '#FFD700' }}>{formatGap(entry.gap_to_leader)}</span>
                </div>
              </div>

              {/* Gauges */}
              <div className="flex gap-2">
                <div className="w-16">
                  <div className="text-xs text-center mb-1" style={{ color: '#B3B3B3' }}>TIRE</div>
                  <TireGauge tireAge={entry.tire_age} size="sm" />
                </div>
                <div className="w-16">
                  <div className="text-xs text-center mb-1" style={{ color: '#B3B3B3' }}>FUEL</div>
                  <FuelGauge fuelRemaining={entry.fuel_remaining} size="sm" />
                </div>
              </div>
            </div>
          </div>
        )})}

        {leaderboard.length === 0 && (
          <div className="text-center py-12" style={{ color: '#808080' }}>
            <div className="text-4xl mb-2">🏎️</div>
            <p className="text-lg">No race data available</p>
            <p className="text-sm mt-1">Load and start a race to see live leaderboard</p>
          </div>
        )}
      </div>
    </div>
  );
};
