import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Types
export interface RaceStatus {
  status: 'idle' | 'playing' | 'paused' | 'stopped';
  current_lap: number | null;
  total_laps: number | null;
  race_id: string | null;
  speed_multiplier: number;
}

export interface AvailableRace {
  race_id: string;
  track: string;
  race_number: number;
  total_laps: number;
  total_cars: number;
}

export interface VehicleState {
  CAR_NUMBER: number;
  DRIVER: string;
  POSITION: number;
  LAP_NUMBER: number;
  LAP_TIME: number;
  BEST_LAP: number;
  tire_age_laps: number;
  estimated_fuel_laps: number;
  laps_since_pit: number;
  lap_time_delta: number;
  track_temp_c?: number;
}

export interface PitStrategy {
  vehicle_id: number;
  lap_number: number;
  recommendation: 'PIT_NOW' | 'PIT_WINDOW_OPEN' | 'CONSIDER_PIT' | 'STAY_OUT';
  confidence: number;
  pit_probability: number;
  predicted_lap_time: number;
  tire_age_laps: number;
  estimated_fuel_laps: number;
  reasoning: string[];
}

export interface Analytics {
  vehicle_state: VehicleState;
  pit_strategy: PitStrategy;
  lap_time_trend: number[];
  tire_degradation_rate: number;
  fuel_consumption_rate: number;
}

export interface LeaderboardEntry {
  position: number;
  car_number: number;
  driver: string;
  lap_number: number;
  last_lap_time: number;
  best_lap: number;
  tire_age: number;
  fuel_remaining: number;
  gap_to_leader: string;
}

export interface RaceEvent {
  timestamp: string;
  event_type: 'lap_start' | 'car_update' | 'lap_complete' | 'race_complete';
  lap_number?: number;
  car_number?: number;
  data: any;
}

// API Service
class RaceAPIService {
  // Race Control
  async getRaceStatus(): Promise<RaceStatus> {
    const response = await api.get('/api/race/status');
    return response.data;
  }

  async getAvailableRaces(): Promise<AvailableRace[]> {
    const response = await api.get('/api/race/available');
    return response.data.races;
  }

  async loadRace(raceId: string, speedMultiplier: number = 1.0): Promise<{ message: string; race_id: string; total_laps: number }> {
    const response = await api.post('/api/race/load', {
      race_id: raceId,
      speed_multiplier: speedMultiplier,
    });
    return response.data;
  }

  async controlRace(action: 'play' | 'pause' | 'resume' | 'stop'): Promise<{ message: string; status: string }> {
    const response = await api.post('/api/race/control', { action });
    return response.data;
  }

  // Strategy & Analytics
  async getPitStrategy(vehicleId: number): Promise<PitStrategy> {
    const response = await api.get(`/api/pit-strategy/${vehicleId}`);
    return response.data;
  }

  async getAnalytics(vehicleId: number): Promise<Analytics> {
    const response = await api.get(`/api/analytics/${vehicleId}`);
    return response.data;
  }

  async getLeaderboard(): Promise<LeaderboardEntry[]> {
    const response = await api.get('/api/leaderboard');
    return response.data.leaderboard;
  }

  async getRecentEvents(limit: number = 20): Promise<RaceEvent[]> {
    const response = await api.get(`/api/events/recent?limit=${limit}`);
    return response.data.events;
  }

  async getHealth(): Promise<{ status: string; models_loaded: boolean; replay_ready: boolean }> {
    const response = await api.get('/health');
    return response.data;
  }
}

export const raceAPI = new RaceAPIService();

// Polling Hook Helper
export class PollingManager {
  private intervals: Map<string, number> = new Map();

  startPolling(key: string, callback: () => void, intervalMs: number = 1000) {
    this.stopPolling(key);
    // Call immediately first
    callback();
    // Then set up interval
    const interval = setInterval(callback, intervalMs);
    this.intervals.set(key, interval);
  }

  stopPolling(key: string) {
    const interval = this.intervals.get(key);
    if (interval) {
      clearInterval(interval);
      this.intervals.delete(key);
    }
  }

  stopAll() {
    this.intervals.forEach(interval => clearInterval(interval));
    this.intervals.clear();
  }

  isPolling(key: string): boolean {
    return this.intervals.has(key);
  }
}

export const pollingManager = new PollingManager();
