import React, { useEffect, useState } from 'react';
import type { LeaderboardEntry } from '../services/api';

interface MiniMapProps {
  leaderboard: LeaderboardEntry[];
  trackName: string;
}

// Simple SVG track representations
const trackPaths: Record<string, { path: string; width: number; height: number; sectors: { x: number; y: number; label: string }[] }> = {
  'barber-motorsports-park': {
    path: 'M 50,200 Q 100,150 150,180 L 200,160 Q 250,140 280,180 L 300,200 Q 320,240 300,280 L 280,320 Q 240,340 200,320 L 150,300 Q 100,280 80,240 Z',
    width: 350,
    height: 350,
    sectors: [
      { x: 100, y: 170, label: 'S1' },
      { x: 260, y: 170, label: 'S2' },
      { x: 200, y: 310, label: 'S3' }
    ]
  },
  'indianapolis': {
    path: 'M 50,100 L 300,100 Q 320,100 320,120 L 320,250 Q 320,270 300,270 L 50,270 Q 30,270 30,250 L 30,120 Q 30,100 50,100 Z',
    width: 350,
    height: 350,
    sectors: [
      { x: 175, y: 90, label: 'Front Straight' },
      { x: 310, y: 185, label: 'Turn 1' },
      { x: 175, y: 280, label: 'Turn 3' },
      { x: 40, y: 185, label: 'Turn 2' }
    ]
  },
  'default': {
    path: 'M 50,180 Q 100,120 180,150 L 250,130 Q 300,150 300,200 L 280,280 Q 240,320 180,300 L 100,280 Q 60,250 50,200 Z',
    width: 350,
    height: 350,
    sectors: [
      { x: 150, y: 140, label: 'S1' },
      { x: 280, y: 180, label: 'S2' },
      { x: 150, y: 290, label: 'S3' }
    ]
  }
};

export const MiniMap: React.FC<MiniMapProps> = ({ leaderboard, trackName }) => {
  const [animationProgress, setAnimationProgress] = useState(0);
  
  // Get track configuration
  const trackKey = trackName.toLowerCase().includes('barber') 
    ? 'barber-motorsports-park' 
    : trackName.toLowerCase().includes('indianapolis')
    ? 'indianapolis'
    : 'default';
  
  const track = trackPaths[trackKey];

  // Animate car positions around track
  useEffect(() => {
    const interval = setInterval(() => {
      setAnimationProgress(prev => (prev + 0.01) % 1);
    }, 50);
    return () => clearInterval(interval);
  }, []);

  // Calculate position on track path based on lap progress
  const getCarPosition = (lapProgress: number) => {
    // Simulate position around track (0-1)
    const angle = lapProgress * Math.PI * 2;
    const centerX = track.width / 2;
    const centerY = track.height / 2;
    const radiusX = track.width / 3;
    const radiusY = track.height / 3;
    
    return {
      x: centerX + Math.cos(angle) * radiusX,
      y: centerY + Math.sin(angle) * radiusY
    };
  };

  return (
    <div style={{ backgroundColor: '#1A1A1A', border: '1px solid #4D4D4D', borderRadius: '0.5rem', padding: '1rem' }}>
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-lg font-bold font-racing" style={{ color: '#E60000' }}>
          🗺️ TRACK MAP
        </h3>
        <span className="text-xs font-mono px-2 py-1 rounded" style={{ backgroundColor: '#2A2A2A', color: '#B3B3B3' }}>
          LIVE POSITIONS
        </span>
      </div>

      <div className="relative" style={{ backgroundColor: '#0A0A0A', borderRadius: '0.5rem', padding: '1rem' }}>
        <svg width="100%" height="300" viewBox={`0 0 ${track.width} ${track.height}`}>
          {/* Track outline */}
          <path
            d={track.path}
            fill="none"
            stroke="#4D4D4D"
            strokeWidth="40"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d={track.path}
            fill="none"
            stroke="#2A2A2A"
            strokeWidth="36"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          
          {/* Start/Finish line */}
          <rect x="40" y="175" width="4" height="30" fill="#E60000" />
          <rect x="40" y="175" width="4" height="30" fill="#FFFFFF" opacity="0.3" />

          {/* Sector markers */}
          {track.sectors.map((sector, idx) => (
            <g key={idx}>
              <circle cx={sector.x} cy={sector.y} r="15" fill="#2A2A2A" stroke="#E60000" strokeWidth="2" />
              <text 
                x={sector.x} 
                y={sector.y + 5} 
                fill="#E60000" 
                fontSize="12" 
                fontWeight="bold" 
                textAnchor="middle"
              >
                {sector.label}
              </text>
            </g>
          ))}

          {/* Car positions - top 5 only for clarity */}
          {leaderboard.slice(0, 8).map((entry, index) => {
            const lapProgress = (entry.lap_number % 1) + animationProgress;
            const pos = getCarPosition(lapProgress);
            const color = index === 0 ? '#FFD700' : index === 1 ? '#C0C0C0' : index === 2 ? '#CD7F32' : '#E60000';
            
            return (
              <g key={entry.car_number}>
                {/* Car dot */}
                <circle 
                  cx={pos.x} 
                  cy={pos.y} 
                  r="8" 
                  fill={color}
                  stroke="#0A0A0A"
                  strokeWidth="2"
                  className="animate-pulse-slow"
                />
                {/* Position label */}
                <text
                  x={pos.x}
                  y={pos.y + 4}
                  fill="#0A0A0A"
                  fontSize="10"
                  fontWeight="bold"
                  textAnchor="middle"
                >
                  {entry.position}
                </text>
                {/* Car number below */}
                <text
                  x={pos.x}
                  y={pos.y + 20}
                  fill="#F5F5F5"
                  fontSize="9"
                  textAnchor="middle"
                  style={{ textShadow: '0 0 3px #0A0A0A' }}
                >
                  #{entry.car_number}
                </text>
              </g>
            );
          })}
        </svg>

        {/* Legend */}
        <div className="grid grid-cols-2 gap-2 mt-3 text-xs">
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 rounded-full" style={{ backgroundColor: '#FFD700' }} />
            <span style={{ color: '#B3B3B3' }}>P1 Leader</span>
          </div>
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 rounded-full" style={{ backgroundColor: '#E60000' }} />
            <span style={{ color: '#B3B3B3' }}>Top 8</span>
          </div>
        </div>
      </div>
    </div>
  );
};
