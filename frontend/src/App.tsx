import { BrowserRouter as Router, Routes, Route, Link, useLocation } from 'react-router-dom';
import { LiveRaceMonitor } from './pages/LiveRaceMonitor';
import { PitStrategyAdvisor } from './pages/PitStrategyAdvisor';
import { HistoricalComparison } from './pages/HistoricalComparison';
import './index.css';

function Navigation() {
  const location = useLocation();

  const isActive = (path: string) => location.pathname === path;

  return (
    <nav style={{ backgroundColor: '#1A1A1A', borderBottom: '2px solid #E60000', boxShadow: '0 0 40px rgba(230, 0, 0, 0.7)' }}>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-20">
          {/* Logo/Brand */}
          <div className="flex items-center gap-3">
            <div className="text-4xl">🏎️</div>
            <div>
              <h1 className="text-2xl font-bold font-racing tracking-wider" style={{ color: '#E60000' }}>
                TOYOTA GR CUP
              </h1>
              <p className="text-xs font-mono" style={{ color: '#B3B3B3' }}>AI RACE STRATEGY OPTIMIZER</p>
            </div>
          </div>

          {/* Navigation Links */}
          <div className="flex gap-4">
            <Link
              to="/"
              className="px-6 py-3 rounded-md font-racing font-semibold transition-all duration-200"
              style={isActive('/')
                ? { backgroundColor: '#E60000', color: 'white', boxShadow: '0 0 20px rgba(230, 0, 0, 0.5)' }
                : { backgroundColor: '#2A2A2A', color: '#F5F5F5', border: '1px solid #4D4D4D' }
              }
            >
              🏁 LIVE MONITOR
            </Link>
            <Link
              to="/strategy"
              className="px-6 py-3 rounded-md font-racing font-semibold transition-all duration-200"
              style={isActive('/strategy')
                ? { backgroundColor: '#E60000', color: 'white', boxShadow: '0 0 20px rgba(230, 0, 0, 0.5)' }
                : { backgroundColor: '#2A2A2A', color: '#F5F5F5', border: '1px solid #4D4D4D' }
              }
            >
              🎯 PIT STRATEGY
            </Link>
            <Link
              to="/historical"
              className="px-6 py-3 rounded-md font-racing font-semibold transition-all duration-200"
              style={isActive('/historical')
                ? { backgroundColor: '#E60000', color: 'white', boxShadow: '0 0 20px rgba(230, 0, 0, 0.5)' }
                : { backgroundColor: '#2A2A2A', color: '#F5F5F5', border: '1px solid #4D4D4D' }
              }
            >
              📊 HISTORICAL
            </Link>
          </div>
        </div>
      </div>
    </nav>
  );
}

function App() {
  return (
    <Router>
      <div className="min-h-screen" style={{ backgroundColor: '#0A0A0A' }}>
        <Navigation />
        <Routes>
          <Route path="/" element={<LiveRaceMonitor />} />
          <Route path="/strategy" element={<PitStrategyAdvisor />} />
          <Route path="/historical" element={<HistoricalComparison />} />
        </Routes>
      </div>
    </Router>
  );
}

export default App;
