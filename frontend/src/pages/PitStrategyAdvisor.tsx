import React, { useState, useEffect } from 'react';
import { raceAPI } from '../services/api';
import type { PitStrategy, Analytics, LeaderboardEntry } from '../services/api';
import { PitStrategyCard } from '../components/PitStrategyCard';
import { TireGauge, FuelGauge } from '../components/Gauges';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

export const PitStrategyAdvisor: React.FC = () => {
  console.log('PitStrategyAdvisor rendering');
  const [leaderboard, setLeaderboard] = useState<LeaderboardEntry[]>([]);
  const [selectedVehicle, setSelectedVehicle] = useState<number | null>(null);
  const [strategy, setStrategy] = useState<PitStrategy | null>(null);
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadLeaderboard();
    const interval = setInterval(loadLeaderboard, 2000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (selectedVehicle) {
      loadStrategyAndAnalytics();
    }
  }, [selectedVehicle]);

  const loadLeaderboard = async () => {
    try {
      const data = await raceAPI.getLeaderboard();
      setLeaderboard(data);
      // Don't auto-select - let user choose
    } catch (error) {
      console.error('Failed to load leaderboard:', error);
    }
  };

  const loadStrategyAndAnalytics = async () => {
    if (!selectedVehicle) return;
    setLoading(true);
    try {
      const [strategyData, analyticsData] = await Promise.all([
        raceAPI.getPitStrategy(selectedVehicle),
        raceAPI.getAnalytics(selectedVehicle),
      ]);
      setStrategy(strategyData);
      setAnalytics(analyticsData);
    } catch (error) {
      console.error('Failed to load strategy:', error);
    } finally {
      setLoading(false);
    }
  };

  const selectedDriver = leaderboard.find((entry) => entry.car_number === selectedVehicle);

  // Prepare lap time trend chart data
  const lapTimeTrendData = analytics?.lap_time_trend?.map((time, index) => ({
    lap: index + 1,
    lapTime: time,
  })) || [];

  return (
    <div className="min-h-screen p-6" style={{ backgroundColor: '#0A0A0A' }}>
      {/* Header */}
      <div className="mb-6">
        <h1 className="text-4xl font-bold font-racing mb-2 flex items-center gap-3" style={{ color: '#E60000' }}>
          <span className="text-5xl">🎯</span>
          PIT STRATEGY ADVISOR
        </h1>
        <p className="text-sm" style={{ color: '#B3B3B3' }}>Real-time pit window predictions powered by ML</p>
        
        {/* ML Demo Guide */}
        {!selectedVehicle && leaderboard.length > 0 && (
          <div className="mt-4 p-4 rounded-lg border-2" style={{ backgroundColor: '#2A2A2A', borderColor: '#E60000' }}>
            <div className="flex items-start gap-3">
              <span className="text-3xl">🤖</span>
              <div>
                <h3 className="font-bold text-lg mb-2" style={{ color: '#E60000' }}>ML Model Demo</h3>
                <p className="text-sm mb-3" style={{ color: '#F5F5F5' }}>
                  Our machine learning model analyzes tire degradation, fuel consumption, and lap times to predict optimal pit stop windows.
                </p>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-2 text-xs">
                  <div className="p-2 rounded" style={{ backgroundColor: '#1A1A1A' }}>
                    <div className="font-bold mb-1" style={{ color: '#00FF00' }}>✓ Tire Wear Prediction</div>
                    <div style={{ color: '#B3B3B3' }}>Analyzes lap-by-lap degradation patterns</div>
                  </div>
                  <div className="p-2 rounded" style={{ backgroundColor: '#1A1A1A' }}>
                    <div className="font-bold mb-1" style={{ color: '#FFD700' }}>✓ Fuel Strategy</div>
                    <div style={{ color: '#B3B3B3' }}>Calculates remaining laps on current fuel</div>
                  </div>
                  <div className="p-2 rounded" style={{ backgroundColor: '#1A1A1A' }}>
                    <div className="font-bold mb-1" style={{ color: '#0066FF' }}>✓ Performance Metrics</div>
                    <div style={{ color: '#B3B3B3' }}>Predicts lap time impact of pit stops</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Vehicle Selector */}
      <div style={{ backgroundColor: '#1A1A1A', border: '1px solid #4D4D4D', borderRadius: '0.5rem', padding: '1rem', boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.1)', marginBottom: '1.5rem' }}>
        <div className="flex items-center justify-between mb-3">
          <label className="block text-sm font-semibold" style={{ color: '#B3B3B3' }}>SELECT VEHICLE</label>
          {leaderboard.length > 0 && !selectedVehicle && (
            <div className="flex items-center gap-2 px-3 py-1 rounded animate-pulse" style={{ backgroundColor: '#E60000' }}>
              <span className="text-xs font-bold text-white">👆 Click a car to view ML predictions</span>
            </div>
          )}
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-2">
          {leaderboard.map((entry, index) => (
            <button
              key={`${entry.car_number}-${entry.driver}-${index}`}
              onClick={() => setSelectedVehicle(entry.car_number)}
              className="p-3 rounded-lg font-mono font-bold transition-all duration-200"
              style={selectedVehicle === entry.car_number
                ? { backgroundColor: '#E60000', color: 'white', boxShadow: '0 0 20px rgba(230, 0, 0, 0.5)' }
                : { backgroundColor: '#2A2A2A', color: '#F5F5F5', border: '1px solid #4D4D4D' }
              }
            >
              <div className="text-xs" style={{ color: selectedVehicle === entry.car_number ? '#FFD700' : '#B3B3B3' }}>#{entry.car_number}</div>
              <div className="text-sm truncate">{entry.driver}</div>
            </button>
          ))}
        </div>
      </div>

      {/* Main Content */}
      {selectedVehicle && selectedDriver ? (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Column - Strategy Card */}
          <div className="lg:col-span-1">
            {loading || !strategy ? (
              <div style={{ backgroundColor: '#1A1A1A', border: '1px solid #4D4D4D', borderRadius: '0.5rem', padding: '1rem', boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.1)', display: 'flex', alignItems: 'center', justifyContent: 'center', height: '24rem' }}>
                <div className="text-center">
                  <div className="text-6xl mb-4 animate-spin-slow">⚙️</div>
                  <p className="text-xl" style={{ color: '#B3B3B3' }}>Calculating strategy...</p>
                </div>
              </div>
            ) : (
              <PitStrategyCard strategy={strategy} />
            )}
          </div>

          {/* Right Column - Analytics */}
          <div className="lg:col-span-2 space-y-6">
            {/* Vehicle Info Card */}
            {selectedDriver && (
            <div style={{ backgroundColor: '#1A1A1A', border: '1px solid #4D4D4D', borderRadius: '0.5rem', padding: '1rem', boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.1)' }}>
              <h2 className="text-2xl font-bold font-racing mb-4" style={{ color: '#E60000' }}>
                {selectedDriver.driver} - #{selectedDriver.car_number}
              </h2>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                <div className="p-3 rounded border" style={{ backgroundColor: '#2A2A2A', borderColor: '#4D4D4D' }}>
                  <div className="text-xs mb-1" style={{ color: '#B3B3B3' }}>POSITION</div>
                  <div className="text-3xl font-bold font-mono" style={{ color: '#FFD700' }}>{selectedDriver.position}</div>
                </div>
                <div className="p-3 rounded border" style={{ backgroundColor: '#2A2A2A', borderColor: '#4D4D4D' }}>
                  <div className="text-xs mb-1" style={{ color: '#B3B3B3' }}>LAP</div>
                  <div className="text-3xl font-bold font-mono" style={{ color: '#F5F5F5' }}>{selectedDriver.lap_number}</div>
                </div>
                <div className="p-3 rounded border" style={{ backgroundColor: '#2A2A2A', borderColor: '#4D4D4D' }}>
                  <div className="text-xs mb-1" style={{ color: '#B3B3B3' }}>LAST LAP</div>
                  <div className="text-xl font-bold font-mono" style={{ color: '#F5F5F5' }}>
                    {selectedDriver.last_lap_time?.toFixed(3) || '0.000'}s
                  </div>
                </div>
                <div className="p-3 rounded border" style={{ backgroundColor: '#2A2A2A', borderColor: '#4D4D4D' }}>
                  <div className="text-xs mb-1" style={{ color: '#B3B3B3' }}>BEST LAP</div>
                  <div className="text-xl font-bold font-mono" style={{ color: '#00FF00' }}>
                    {selectedDriver.best_lap?.toFixed(3) || '0.000'}s
                  </div>
                </div>
              </div>

              {/* Tire & Fuel Gauges */}
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <div className="text-sm font-semibold mb-2 text-center" style={{ color: '#B3B3B3' }}>TIRE CONDITION</div>
                  <TireGauge tireAge={selectedDriver.tire_age} size="lg" />
                </div>
                <div>
                  <div className="text-sm font-semibold mb-2 text-center" style={{ color: '#B3B3B3' }}>FUEL REMAINING</div>
                  <FuelGauge fuelRemaining={selectedDriver.fuel_remaining} size="lg" />
                </div>
              </div>
            </div>
            )}

            {/* Lap Time Trend Chart */}
            {analytics && lapTimeTrendData.length > 0 && (
              <div style={{ backgroundColor: '#1A1A1A', border: '1px solid #4D4D4D', borderRadius: '0.5rem', padding: '1rem', boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.1)' }}>
                <h3 className="text-xl font-bold font-racing mb-4" style={{ color: '#E60000' }}>LAP TIME TREND</h3>
                <ResponsiveContainer width="100%" height={300}>
                  <LineChart data={lapTimeTrendData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#4D4D4D" />
                    <XAxis 
                      dataKey="lap" 
                      stroke="#B3B3B3" 
                      label={{ value: 'Lap Number', position: 'insideBottom', offset: -5, fill: '#B3B3B3' }}
                    />
                    <YAxis 
                      stroke="#B3B3B3" 
                      label={{ value: 'Lap Time (s)', angle: -90, position: 'insideLeft', fill: '#B3B3B3' }}
                      domain={['dataMin - 0.5', 'dataMax + 0.5']}
                    />
                    <Tooltip 
                      contentStyle={{ backgroundColor: '#1A1A1A', border: '1px solid #4D4D4D', borderRadius: '8px' }}
                      labelStyle={{ color: '#B3B3B3' }}
                      itemStyle={{ color: '#E60000' }}
                    />
                    <Legend wrapperStyle={{ color: '#B3B3B3' }} />
                    <Line 
                      type="monotone" 
                      dataKey="lapTime" 
                      stroke="#E60000" 
                      strokeWidth={3} 
                      dot={{ fill: '#E60000', r: 4 }}
                      activeDot={{ r: 6 }}
                      name="Lap Time"
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}

            {/* Performance Metrics */}
            {analytics && (
              <div style={{ backgroundColor: '#1A1A1A', border: '1px solid #4D4D4D', borderRadius: '0.5rem', padding: '1rem', boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.1)' }}>
                <h3 className="text-xl font-bold font-racing mb-4" style={{ color: '#E60000' }}>PERFORMANCE METRICS</h3>
                <div className="grid grid-cols-2 gap-4">
                  <div className="p-4 rounded border" style={{ backgroundColor: '#2A2A2A', borderColor: '#4D4D4D' }}>
                    <div className="text-sm mb-2" style={{ color: '#B3B3B3' }}>TIRE DEGRADATION RATE</div>
                    <div className="text-2xl font-bold font-mono" style={{ color: '#FFD700' }}>
                      {analytics.tire_degradation_rate?.toFixed(4) || '0.0000'}s/lap
                    </div>
                  </div>
                  <div className="p-4 rounded border" style={{ backgroundColor: '#2A2A2A', borderColor: '#4D4D4D' }}>
                    <div className="text-sm mb-2" style={{ color: '#B3B3B3' }}>FUEL CONSUMPTION RATE</div>
                    <div className="text-2xl font-bold font-mono" style={{ color: '#0066FF' }}>
                      {analytics.fuel_consumption_rate?.toFixed(3) || '0.000'} laps/unit
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div style={{ backgroundColor: '#1A1A1A', border: '1px solid #4D4D4D', borderRadius: '0.5rem', padding: '1rem', boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.1)', display: 'flex', alignItems: 'center', justifyContent: 'center', height: '24rem' }}>
          <div className="text-center">
            <div className="text-6xl mb-4">🏎️</div>
            <p className="text-xl" style={{ color: '#B3B3B3' }}>Load a race to view pit strategy</p>
          </div>
        </div>
      )}
    </div>
  );
};
