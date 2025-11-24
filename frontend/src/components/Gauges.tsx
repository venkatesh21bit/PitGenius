import React from 'react';

interface TireGaugeProps {
  tireAge: number;
  maxAge?: number;
  size?: 'sm' | 'md' | 'lg';
}

export const TireGauge: React.FC<TireGaugeProps> = ({ tireAge, maxAge = 30, size = 'md' }) => {
  const age = Number(tireAge) || 0;
  const percentage = Math.min((age / maxAge) * 100, 100);
  
  const getColor = () => {
    if (percentage < 40) return '#00FF00';
    if (percentage < 70) return '#FFD700';
    return '#E60000';
  };

  const sizeClasses = {
    sm: 'h-16 text-xs',
    md: 'h-24 text-sm',
    lg: 'h-32 text-base',
  };

  return (
    <div className={`gauge-container ${sizeClasses[size]}`}>
      <div 
        className="absolute bottom-0 left-0 right-0 transition-all duration-500"
        style={{ height: `${percentage}%`, backgroundColor: getColor() }}
      />
      <div className="absolute inset-0 flex flex-col items-center justify-center z-10">
        <span className="text-2xl font-bold font-mono">{age}</span>
        <span className="text-xs" style={{ color: '#B3B3B3' }}>LAPS</span>
      </div>
    </div>
  );
};

interface FuelGaugeProps {
  fuelRemaining: number;
  maxFuel?: number;
  size?: 'sm' | 'md' | 'lg';
}

export const FuelGauge: React.FC<FuelGaugeProps> = ({ fuelRemaining, maxFuel = 30, size = 'md' }) => {
  const fuel = Number(fuelRemaining) || 0;
  const percentage = Math.min((fuel / maxFuel) * 100, 100);
  
  const getColor = () => {
    if (percentage > 40) return '#00FF00';
    if (percentage > 20) return '#FFD700';
    return '#E60000';
  };

  const sizeClasses = {
    sm: 'h-16 text-xs',
    md: 'h-24 text-sm',
    lg: 'h-32 text-base',
  };

  const shouldPulse = percentage <= 20;

  return (
    <div className={`gauge-container ${sizeClasses[size]}`}>
      <div 
        className={`absolute bottom-0 left-0 right-0 transition-all duration-500 ${shouldPulse ? 'animate-pulse-slow' : ''}`}
        style={{ height: `${percentage}%`, backgroundColor: getColor() }}
      />
      <div className="absolute inset-0 flex flex-col items-center justify-center z-10">
        <span className="text-2xl font-bold font-mono">{fuel.toFixed(1)}</span>
        <span className="text-xs" style={{ color: '#B3B3B3' }}>LAPS</span>
      </div>
    </div>
  );
};

interface StatusIndicatorProps {
  status: 'live' | 'paused' | 'stopped' | 'idle';
  label?: string;
}

export const StatusIndicator: React.FC<StatusIndicatorProps> = ({ status, label }) => {
  const statusConfig = {
    live: { color: '#00FF00', text: 'LIVE', animation: true },
    paused: { color: '#FFD700', text: 'PAUSED', animation: false },
    stopped: { color: '#808080', text: 'STOPPED', animation: false },
    idle: { color: '#4D4D4D', text: 'IDLE', animation: false },
  };

  const config = statusConfig[status];

  return (
    <div className="flex items-center gap-2">
      <div 
        className={`w-3 h-3 rounded-full ${config.animation ? 'animate-pulse' : ''}`}
        style={{ backgroundColor: config.color }}
      />
      <span className="font-mono text-sm font-semibold">{label || config.text}</span>
    </div>
  );
};

interface PositionBadgeProps {
  position: number;
  size?: 'sm' | 'md' | 'lg';
}

export const PositionBadge: React.FC<PositionBadgeProps> = ({ position, size = 'md' }) => {
  const getStyles = () => {
    if (position === 1) return { backgroundColor: '#FFD700', color: '#0A0A0A' };
    if (position === 2) return { backgroundColor: '#B3B3B3', color: '#0A0A0A' };
    if (position === 3) return { backgroundColor: '#E60000', color: 'white' };
    return { backgroundColor: '#2A2A2A', color: '#F5F5F5', border: '1px solid #4D4D4D' };
  };

  const sizeClasses = {
    sm: 'w-8 h-8 text-sm',
    md: 'w-12 h-12 text-lg',
    lg: 'w-16 h-16 text-2xl',
  };

  return (
    <div 
      className={`${sizeClasses[size]} rounded-md flex items-center justify-center font-bold font-mono shadow-md`}
      style={getStyles()}
    >
      {position}
    </div>
  );
};
