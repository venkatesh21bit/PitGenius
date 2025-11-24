import React, { useState, useEffect } from 'react';
import { raceAPI } from '../services/api';
import type { AvailableRace } from '../services/api';
import { XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, BarChart, Bar } from 'recharts';

export const HistoricalComparison: React.FC = () => {
  const [availableRaces, setAvailableRaces] = useState<AvailableRace[]>([]);
  const [selectedRaces, setSelectedRaces] = useState<string[]>([]);
  const [comparisonData, setComparisonData] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadAvailableRaces();
  }, []);

  const loadAvailableRaces = async () => {
    try {
      const races = await raceAPI.getAvailableRaces();
      setAvailableRaces(races);
    } catch (error) {
      console.error('Failed to load races:', error);
    }
  };

  const toggleRaceSelection = (raceId: string) => {
    setSelectedRaces(prev => {
      if (prev.includes(raceId)) {
        return prev.filter(id => id !== raceId);
      }
      if (prev.length >= 3) {
        return prev; // Max 3 races
      }
      return [...prev, raceId];
    });
  };

  const compareRaces = async () => {
    if (selectedRaces.length < 2) return;
    
    setLoading(true);
    try {
      // Simulate comparison data (in real app, this would fetch from API)
      const mockData = {
        avgLapTimes: selectedRaces.map((raceId) => ({
          race: raceId.split('_')[0].replace(/-/g, ' ').toUpperCase(),
          avgTime: 85 + Math.random() * 5,
          fastestLap: 83 + Math.random() * 3,
          slowestLap: 87 + Math.random() * 4
        })),
        positionChanges: selectedRaces.map((raceId) => ({
          race: raceId.split('_')[0].replace(/-/g, ' ').toUpperCase(),
          overtakes: Math.floor(15 + Math.random() * 20),
          positions: Math.floor(5 + Math.random() * 10)
        })),
        pitStops: selectedRaces.map((raceId) => ({
          race: raceId.split('_')[0].replace(/-/g, ' ').toUpperCase(),
          avgPitTime: 25 + Math.random() * 5,
          totalPits: Math.floor(20 + Math.random() * 15)
        }))
      };
      
      setComparisonData(mockData);
    } catch (error) {
      console.error('Failed to compare races:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen p-6" style={{ backgroundColor: '#0A0A0A' }}>
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-4xl font-bold font-racing mb-2 flex items-center gap-3" style={{ color: '#E60000' }}>
          <span className="text-5xl">📊</span>
          HISTORICAL COMPARISON
        </h1>
        <p className="text-sm" style={{ color: '#B3B3B3' }}>Compare performance metrics across different races</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column - Race Selection */}
        <div className="lg:col-span-1">
          <div style={{ backgroundColor: '#1A1A1A', border: '1px solid #4D4D4D', borderRadius: '0.5rem', padding: '1rem' }}>
            <h2 className="text-xl font-bold font-racing mb-4" style={{ color: '#E60000' }}>
              SELECT RACES
            </h2>
            <p className="text-xs mb-4" style={{ color: '#B3B3B3' }}>
              Choose 2-3 races to compare (max 3)
            </p>

            <div className="space-y-2 mb-4 max-h-96 overflow-y-auto">
              {availableRaces.map(race => {
                const isSelected = selectedRaces.includes(race.race_id);
                return (
                  <button
                    key={race.race_id}
                    onClick={() => toggleRaceSelection(race.race_id)}
                    disabled={!isSelected && selectedRaces.length >= 3}
                    className="w-full p-3 rounded-lg border-2 transition-all text-left"
                    style={isSelected
                      ? { backgroundColor: '#E60000', borderColor: '#FF1A1A', cursor: 'pointer' }
                      : { backgroundColor: '#2A2A2A', borderColor: '#4D4D4D', cursor: 'pointer', opacity: selectedRaces.length >= 3 ? 0.5 : 1 }
                    }
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <div className="font-bold text-sm" style={{ color: isSelected ? 'white' : '#F5F5F5' }}>
                          {race.track.replace(/-/g, ' ').toUpperCase()}
                        </div>
                        <div className="text-xs" style={{ color: isSelected ? '#FFD700' : '#B3B3B3' }}>
                          Race {race.race_number}
                        </div>
                      </div>
                      {isSelected && <span className="text-xl">✓</span>}
                    </div>
                  </button>
                );
              })}
            </div>

            <button
              onClick={compareRaces}
              disabled={selectedRaces.length < 2 || loading}
              className="racing-button w-full"
            >
              {loading ? 'COMPARING...' : `COMPARE ${selectedRaces.length} RACES`}
            </button>
          </div>
        </div>

        {/* Right Column - Comparison Results */}
        <div className="lg:col-span-2">
          {!comparisonData ? (
            <div style={{ backgroundColor: '#1A1A1A', border: '1px solid #4D4D4D', borderRadius: '0.5rem', padding: '3rem', textAlign: 'center' }}>
              <span className="text-6xl">📈</span>
              <h3 className="text-xl font-bold mt-4 mb-2" style={{ color: '#E60000' }}>
                Select races to compare
              </h3>
              <p style={{ color: '#B3B3B3' }}>
                Choose at least 2 races from the left panel to view comparative analytics
              </p>
            </div>
          ) : (
            <div className="space-y-6">
              {/* Lap Times Comparison */}
              <div style={{ backgroundColor: '#1A1A1A', border: '1px solid #4D4D4D', borderRadius: '0.5rem', padding: '1rem' }}>
                <h3 className="text-xl font-bold font-racing mb-4" style={{ color: '#E60000' }}>
                  LAP TIME ANALYSIS
                </h3>
                <ResponsiveContainer width="100%" height={300}>
                  <BarChart data={comparisonData.avgLapTimes}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#4D4D4D" />
                    <XAxis 
                      dataKey="race" 
                      stroke="#B3B3B3" 
                      tick={{ fill: '#B3B3B3' }}
                    />
                    <YAxis 
                      stroke="#B3B3B3" 
                      tick={{ fill: '#B3B3B3' }}
                      label={{ value: 'Seconds', angle: -90, position: 'insideLeft', fill: '#B3B3B3' }}
                    />
                    <Tooltip 
                      contentStyle={{ backgroundColor: '#1A1A1A', border: '1px solid #4D4D4D', borderRadius: '8px' }}
                      labelStyle={{ color: '#B3B3B3' }}
                    />
                    <Legend wrapperStyle={{ color: '#B3B3B3' }} />
                    <Bar dataKey="avgTime" fill="#E60000" name="Average Lap" />
                    <Bar dataKey="fastestLap" fill="#00FF00" name="Fastest Lap" />
                    <Bar dataKey="slowestLap" fill="#FFD700" name="Slowest Lap" />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              {/* Position Changes */}
              <div style={{ backgroundColor: '#1A1A1A', border: '1px solid #4D4D4D', borderRadius: '0.5rem', padding: '1rem' }}>
                <h3 className="text-xl font-bold font-racing mb-4" style={{ color: '#E60000' }}>
                  RACE DYNAMICS
                </h3>
                <ResponsiveContainer width="100%" height={250}>
                  <BarChart data={comparisonData.positionChanges}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#4D4D4D" />
                    <XAxis dataKey="race" stroke="#B3B3B3" tick={{ fill: '#B3B3B3' }} />
                    <YAxis stroke="#B3B3B3" tick={{ fill: '#B3B3B3' }} />
                    <Tooltip 
                      contentStyle={{ backgroundColor: '#1A1A1A', border: '1px solid #4D4D4D', borderRadius: '8px' }}
                      labelStyle={{ color: '#B3B3B3' }}
                    />
                    <Legend wrapperStyle={{ color: '#B3B3B3' }} />
                    <Bar dataKey="overtakes" fill="#0066FF" name="Total Overtakes" />
                    <Bar dataKey="positions" fill="#FFD700" name="Position Changes" />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              {/* Pit Stop Stats */}
              <div style={{ backgroundColor: '#1A1A1A', border: '1px solid #4D4D4D', borderRadius: '0.5rem', padding: '1rem' }}>
                <h3 className="text-xl font-bold font-racing mb-4" style={{ color: '#E60000' }}>
                  PIT STOP PERFORMANCE
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  {comparisonData.pitStops.map((data: any, idx: number) => (
                    <div key={idx} className="p-4 rounded border" style={{ backgroundColor: '#2A2A2A', borderColor: '#4D4D4D' }}>
                      <div className="text-sm font-bold mb-2" style={{ color: '#E60000' }}>{data.race}</div>
                      <div className="space-y-2">
                        <div>
                          <div className="text-xs" style={{ color: '#B3B3B3' }}>Avg Pit Time</div>
                          <div className="text-2xl font-bold font-mono" style={{ color: '#FFD700' }}>
                            {data.avgPitTime.toFixed(1)}s
                          </div>
                        </div>
                        <div>
                          <div className="text-xs" style={{ color: '#B3B3B3' }}>Total Pit Stops</div>
                          <div className="text-xl font-bold font-mono" style={{ color: '#F5F5F5' }}>
                            {data.totalPits}
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
