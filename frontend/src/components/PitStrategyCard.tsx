import React from 'react';
import type { PitStrategy } from '../services/api';

interface PitStrategyCardProps {
  strategy: PitStrategy;
}

export const PitStrategyCard: React.FC<PitStrategyCardProps> = ({ strategy }) => {
  const getRecommendationIcon = () => {
    switch (strategy.recommendation) {
      case 'PIT_NOW':
        return '🚨';
      case 'PIT_WINDOW_OPEN':
        return '⚠️';
      case 'CONSIDER_PIT':
        return '💡';
      case 'STAY_OUT':
        return '✅';
      default:
        return '❓';
    }
  };

  const getRecommendationText = () => {
    switch (strategy.recommendation) {
      case 'PIT_NOW':
        return 'PIT NOW!';
      case 'PIT_WINDOW_OPEN':
        return 'PIT WINDOW OPEN';
      case 'CONSIDER_PIT':
        return 'CONSIDER PITTING';
      case 'STAY_OUT':
        return 'STAY OUT';
      default:
        return 'NO RECOMMENDATION';
    }
  };

  const getRecommendationBgColor = () => {
    switch (strategy.recommendation) {
      case 'PIT_NOW':
        return '#DC2626'; // Red
      case 'PIT_WINDOW_OPEN':
        return '#F59E0B'; // Amber
      case 'CONSIDER_PIT':
        return '#3B82F6'; // Blue
      case 'STAY_OUT':
        return '#10B981'; // Green
      default:
        return '#6B7280'; // Gray
    }
  };

  return (
    <div style={{ backgroundColor: '#141414', border: '1px solid #2A2A2A', borderRadius: '0.5rem', padding: '1.5rem' }}>
      {/* ML Badge */}
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2 px-2 py-1 rounded" style={{ backgroundColor: '#E60000' }}>
          <span className="text-sm">🤖</span>
          <span className="text-xs font-bold text-white">ML PREDICTION</span>
        </div>
        <div className="text-xs font-mono" style={{ color: '#B3B3B3' }}>
          Updated: {new Date().toLocaleTimeString()}
        </div>
      </div>

      {/* Recommendation Header */}
      <div style={{ backgroundColor: getRecommendationBgColor(), borderRadius: '0.5rem', padding: '1rem', marginBottom: '1rem', textAlign: 'center' }}>
        <div style={{ fontSize: '2.25rem', marginBottom: '0.5rem' }}>{getRecommendationIcon()}</div>
        <div style={{ fontSize: '1.5rem', fontWeight: 'bold', fontFamily: 'Chakra Petch, sans-serif' }}>{getRecommendationText()}</div>
        <div style={{ fontSize: '0.875rem', marginTop: '0.5rem', fontFamily: 'monospace' }}>
          Confidence: {((strategy.confidence || 0) * 100).toFixed(1)}% | Probability: {((strategy.pit_probability || 0) * 100).toFixed(1)}%
        </div>
      </div>

      {/* Strategy Details */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: '1rem', marginBottom: '1rem' }}>
        <div style={{ backgroundColor: '#2A2A2A', padding: '0.75rem', borderRadius: '0.25rem', border: '1px solid #4D4D4D' }}>
          <div style={{ fontSize: '0.75rem', color: '#B3B3B3', marginBottom: '0.25rem' }}>TIRE AGE</div>
          <div style={{ fontSize: '1.5rem', fontWeight: 'bold', fontFamily: 'monospace', color: '#E60000' }}>{strategy.tire_age_laps}</div>
          <div style={{ fontSize: '0.75rem', color: '#B3B3B3' }}>LAPS</div>
        </div>
        <div style={{ backgroundColor: '#2A2A2A', padding: '0.75rem', borderRadius: '0.25rem', border: '1px solid #4D4D4D' }}>
          <div style={{ fontSize: '0.75rem', color: '#B3B3B3', marginBottom: '0.25rem' }}>FUEL REMAINING</div>
          <div style={{ fontSize: '1.5rem', fontWeight: 'bold', fontFamily: 'monospace', color: '#FFD700' }}>{(strategy.estimated_fuel_laps || 0).toFixed(1)}</div>
          <div style={{ fontSize: '0.75rem', color: '#B3B3B3' }}>LAPS</div>
        </div>
      </div>

      {/* Predicted Lap Time */}
      <div style={{ backgroundColor: '#2A2A2A', padding: '0.75rem', borderRadius: '0.25rem', border: '1px solid #4D4D4D', marginBottom: '1rem' }}>
        <div style={{ fontSize: '0.75rem', color: '#B3B3B3', marginBottom: '0.25rem' }}>PREDICTED NEXT LAP</div>
        <div style={{ fontSize: '1.875rem', fontWeight: 'bold', fontFamily: 'monospace', color: '#00FF00' }}>
          {(strategy.predicted_lap_time || 0).toFixed(3)}s
        </div>
      </div>

      {/* Reasoning */}
      <div style={{ backgroundColor: '#2A2A2A', padding: '0.75rem', borderRadius: '0.25rem', border: '1px solid #4D4D4D' }}>
        <div style={{ fontSize: '0.875rem', fontWeight: '600', color: '#B3B3B3', marginBottom: '0.5rem' }}>ANALYSIS:</div>
        <ul style={{ display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
          {(strategy.reasoning || []).map((reason, idx) => (
            <li key={idx} style={{ fontSize: '0.75rem', color: '#E8E8E8', display: 'flex', alignItems: 'flex-start', gap: '0.5rem' }}>
              <span style={{ color: '#E60000' }}>▸</span>
              <span>{reason}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
};
