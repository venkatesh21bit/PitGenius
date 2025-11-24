import React, { useState, useEffect } from 'react';

interface Incident {
  id: number;
  lap: number;
  driver: string;
  carNumber: number;
  type: 'collision' | 'spin' | 'off-track' | 'yellow-flag';
  severity: 'low' | 'medium' | 'high';
  description: string;
  timestamp: Date;
}

interface RaceIncidentsProps {
  currentLap: number;
  leaderboard: any[];
}

export const RaceIncidents: React.FC<RaceIncidentsProps> = ({ currentLap, leaderboard }) => {
  const [incidents, setIncidents] = useState<Incident[]>([]);

  useEffect(() => {
    // Simulate random race incidents based on lap number
    const generateIncident = () => {
      if (Math.random() < 0.15 && leaderboard.length > 0) { // 15% chance per check
        const randomDriver = leaderboard[Math.floor(Math.random() * leaderboard.length)];
        const incidentTypes: Array<Incident['type']> = ['collision', 'spin', 'off-track', 'yellow-flag'];
        const type = incidentTypes[Math.floor(Math.random() * incidentTypes.length)];
        
        const descriptions: Record<Incident['type'], string[]> = {
          'collision': [
            'made contact with another car in Turn 3',
            'bumped while overtaking',
            'minor contact with wall'
          ],
          'spin': [
            'spun out at Turn 5 - recovered',
            'lost control on exit - continued',
            '360° spin but kept engine running'
          ],
          'off-track': [
            'went wide at chicane - lost 2 positions',
            'ran off track avoiding slower traffic',
            'cut across grass - no penalty'
          ],
          'yellow-flag': [
            'debris on track - caution period',
            'safety car deployed',
            'track obstruction cleared'
          ]
        };

        const severity: Incident['severity'] = 
          type === 'yellow-flag' ? 'high' :
          type === 'collision' ? 'medium' :
          Math.random() > 0.5 ? 'low' : 'medium';

        const newIncident: Incident = {
          id: Date.now() + Math.random(),
          lap: currentLap,
          driver: randomDriver.driver,
          carNumber: randomDriver.car_number,
          type,
          severity,
          description: descriptions[type][Math.floor(Math.random() * descriptions[type].length)],
          timestamp: new Date()
        };

        setIncidents(prev => [newIncident, ...prev].slice(0, 10));
      }
    };

    const interval = setInterval(generateIncident, 8000); // Check every 8 seconds
    return () => clearInterval(interval);
  }, [currentLap, leaderboard]);

  const getIncidentIcon = (type: Incident['type']) => {
    switch (type) {
      case 'collision': return '💥';
      case 'spin': return '🌀';
      case 'off-track': return '🏁';
      case 'yellow-flag': return '🚩';
      default: return '⚠️';
    }
  };

  const getIncidentColor = (severity: Incident['severity']) => {
    switch (severity) {
      case 'high': return '#E60000';
      case 'medium': return '#FFA500';
      case 'low': return '#FFD700';
      default: return '#B3B3B3';
    }
  };

  const getSeverityLabel = (severity: Incident['severity']) => {
    switch (severity) {
      case 'high': return 'HIGH';
      case 'medium': return 'MEDIUM';
      case 'low': return 'MINOR';
      default: return 'INFO';
    }
  };

  return (
    <div style={{ backgroundColor: '#1A1A1A', border: '1px solid #4D4D4D', borderRadius: '0.5rem', padding: '1rem' }}>
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-lg font-bold font-racing" style={{ color: '#E60000' }}>
          ⚠️ RACE INCIDENTS
        </h3>
        <span className="text-xs font-mono px-2 py-1 rounded" style={{ backgroundColor: '#2A2A2A', color: '#FFD700' }}>
          {incidents.length} EVENTS
        </span>
      </div>

      <div className="space-y-2 max-h-80 overflow-y-auto" style={{ scrollbarWidth: 'thin', scrollbarColor: '#E60000 #1A1A1A' }}>
        {incidents.length === 0 ? (
          <div className="text-center py-8">
            <span className="text-4xl">✅</span>
            <p className="text-sm mt-2" style={{ color: '#00FF00' }}>Clean race - no incidents yet!</p>
          </div>
        ) : (
          incidents.map(incident => (
            <div
              key={incident.id}
              className="p-3 rounded border-l-4"
              style={{
                backgroundColor: '#2A2A2A',
                borderLeftColor: getIncidentColor(incident.severity)
              }}
            >
              <div className="flex items-start justify-between gap-2 mb-2">
                <div className="flex items-center gap-2">
                  <span className="text-xl">{getIncidentIcon(incident.type)}</span>
                  <div>
                    <div className="font-bold text-sm" style={{ color: '#F5F5F5' }}>
                      {incident.driver} (#{incident.carNumber})
                    </div>
                    <div className="text-xs font-mono" style={{ color: '#B3B3B3' }}>
                      Lap {incident.lap} • {incident.timestamp.toLocaleTimeString()}
                    </div>
                  </div>
                </div>
                <span 
                  className="text-xs font-bold px-2 py-1 rounded"
                  style={{ 
                    backgroundColor: getIncidentColor(incident.severity),
                    color: '#0A0A0A'
                  }}
                >
                  {getSeverityLabel(incident.severity)}
                </span>
              </div>
              <p className="text-xs" style={{ color: '#E8E8E8' }}>
                {incident.description}
              </p>
            </div>
          ))
        )}
      </div>
    </div>
  );
};
