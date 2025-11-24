"""
FastAPI service for real-time pit strategy predictions.

Endpoints:
- GET  /api/race/status - Current race status
- GET  /api/pit-strategy/{vehicle_id} - Pit strategy prediction
- GET  /api/analytics/{vehicle_id} - Detailed analytics
- POST /api/race/load - Load a race for replay
- POST /api/race/control - Control replay (play/pause/stop)
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import joblib
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from src.replay.replay import RaceReplayEngine


# ============================================================================
# APPLICATION STATE
# ============================================================================

class AppState:
    """In-memory application state."""
    
    def __init__(self):
        # Paths - use relative paths that work in Docker and locally
        self.base_dir = Path(__file__).parent.parent.parent
        self.data_path = self.base_dir / "data" / "clean" / "features_engineered.parquet"
        self.model_dir = self.base_dir / "models"
        
        # Load models
        print("Loading models...")
        print(f"Model directory: {self.model_dir}")
        self.lgb_classifier = joblib.load(self.model_dir / "lightgbm_pit_classifier.joblib")
        self.lgb_regressor = joblib.load(self.model_dir / "lightgbm_laptime_regressor.joblib")
        self.label_encoders = joblib.load(self.model_dir / "label_encoders_clf.joblib")
        print("Models loaded successfully")
        
        # Initialize replay engine
        print("Initializing replay engine...")
        self.replay_engine = RaceReplayEngine(self.data_path, speed_multiplier=1.0)
        print("Replay engine initialized")
        
        # Feature names
        self.numerical_features = []
        self.categorical_features = []
        self._load_feature_names()
        
        # Event history (last 100 events)
        self.event_history = []
        self.max_history = 100
        
        # Add event listener
        self.replay_engine.add_event_listener(self._on_replay_event)
        
        # Vehicle predictions cache
        self.predictions_cache = {}
    
    def _load_feature_names(self):
        """Load feature names from file."""
        feature_file = self.base_dir / "data" / "clean" / "feature_list.txt"
        
        with open(feature_file, 'r') as f:
            section = None
            for line in f:
                line = line.strip()
                if line.startswith('# Numerical'):
                    section = 'numerical'
                elif line.startswith('# Categorical'):
                    section = 'categorical'
                elif line and not line.startswith('#'):
                    if section == 'numerical':
                        self.numerical_features.append(line)
                    elif section == 'categorical':
                        self.categorical_features.append(line)
    
    def _on_replay_event(self, event: Dict[str, Any]):
        """Handle replay events."""
        # Store in history
        self.event_history.append(event)
        if len(self.event_history) > self.max_history:
            self.event_history.pop(0)
        
        # Clear predictions cache on new lap
        if event['type'] == 'lap_start':
            self.predictions_cache = {}
    
    def prepare_features(self, vehicle_state: Dict[str, Any]) -> pd.DataFrame:
        """Prepare features for model prediction."""
        full_features = vehicle_state['_full_features']
        
        # Select features
        all_features = self.numerical_features + self.categorical_features
        available_features = [f for f in all_features if f in full_features]
        
        X = pd.DataFrame([full_features])[available_features]
        
        # Handle missing values
        for col in self.numerical_features:
            if col in X.columns and X[col].isna().any():
                X[col].fillna(X[col].median(), inplace=True)
        
        # Encode categorical
        for col in self.categorical_features:
            if col in X.columns and col in self.label_encoders:
                le = self.label_encoders[col]
                X[col] = le.transform(X[col].astype(str))
        
        return X
    
    def predict_pit_strategy(self, vehicle_state: Dict[str, Any]) -> Dict[str, Any]:
        """Predict pit strategy for a vehicle."""
        # Prepare features
        X = self.prepare_features(vehicle_state)
        
        # Predict pit probability
        pit_prob = float(self.lgb_classifier.predict_proba(X)[0, 1])
        
        # Predict lap time delta
        lap_delta = float(self.lgb_regressor.predict(X)[0])
        
        # Decision logic
        fuel_critical = vehicle_state['estimated_fuel_laps'] is not None and vehicle_state['estimated_fuel_laps'] < 3
        
        if fuel_critical:
            recommendation = "PIT_NOW"
            confidence = 1.0
            reason = "Fuel critical (<3 laps remaining)"
        elif pit_prob > 0.9:
            recommendation = "PIT_NOW"
            confidence = pit_prob
            reason = "High pit probability (tire/fuel degradation)"
        elif pit_prob > 0.7:
            recommendation = "PIT_WINDOW_OPEN"
            confidence = pit_prob
            reason = "Pit window opening (monitor competitors)"
        elif pit_prob > 0.5:
            recommendation = "CONSIDER_PIT"
            confidence = pit_prob
            reason = "Borderline pit window (check strategy)"
        else:
            recommendation = "STAY_OUT"
            confidence = 1 - pit_prob
            reason = "No pit required (tires/fuel OK)"
        
        return {
            'recommendation': recommendation,
            'confidence': confidence,
            'pit_probability': pit_prob,
            'predicted_lap_delta': lap_delta,
            'reason': reason,
            'fuel_critical': fuel_critical,
            'tire_age_laps': vehicle_state['tire_age_laps'],
            'estimated_fuel_laps': vehicle_state['estimated_fuel_laps']
        }


# Initialize app state
app_state = AppState()


# ============================================================================
# FASTAPI APPLICATION
# ============================================================================

app = FastAPI(
    title="Toyota GR Cup Pit Strategy API",
    description="Real-time pit strategy predictions for Toyota GR Cup racing",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class RaceLoadRequest(BaseModel):
    race_id: str
    speed_multiplier: Optional[float] = 1.0


class RaceControlRequest(BaseModel):
    action: str  # "play", "pause", "resume", "stop"
    start_lap: Optional[int] = 1
    end_lap: Optional[int] = None


class RaceStatusResponse(BaseModel):
    status: str
    race_id: Optional[str]
    current_lap: int
    total_laps: int
    progress: float
    speed_multiplier: float


class PitStrategyResponse(BaseModel):
    vehicle_id: int
    current_lap: int
    recommendation: str
    confidence: float
    pit_probability: float
    predicted_lap_delta: float
    reason: str
    fuel_critical: bool
    tire_age_laps: int
    estimated_fuel_laps: Optional[float]


class AnalyticsResponse(BaseModel):
    vehicle_id: int
    current_lap: int
    position: Optional[int]
    gap_to_leader: Optional[float]
    tire_age_laps: int
    stint_number: int
    estimated_fuel_laps: Optional[float]
    degradation_rate: Optional[float]
    recent_lap_times: List[float]
    pit_strategy: PitStrategyResponse


# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "Toyota GR Cup Pit Strategy API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": [
            "/api/race/status",
            "/api/race/available",
            "/api/race/load",
            "/api/race/control",
            "/api/pit-strategy/{vehicle_id}",
            "/api/analytics/{vehicle_id}"
        ]
    }


@app.get("/api/race/status", response_model=RaceStatusResponse)
async def get_race_status():
    """Get current race status."""
    status = app_state.replay_engine.get_race_status()
    return RaceStatusResponse(**status)


@app.get("/api/race/available")
async def get_available_races():
    """Get list of available races."""
    races = app_state.replay_engine.get_available_races()
    return {
        "races": races,
        "total": len(races)
    }


@app.post("/api/race/load")
async def load_race(request: RaceLoadRequest):
    """Load a race for replay."""
    try:
        # Update speed multiplier
        app_state.replay_engine.speed_multiplier = request.speed_multiplier
        
        # Load race
        metadata = app_state.replay_engine.load_race(request.race_id)
        
        return {
            "status": "success",
            "message": f"Loaded race: {request.race_id}",
            "metadata": metadata
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/race/control")
async def control_race(request: RaceControlRequest, background_tasks: BackgroundTasks):
    """Control race replay (play/pause/stop)."""
    action = request.action.lower()
    
    try:
        if action == "play":
            # Start replay in background
            background_tasks.add_task(
                app_state.replay_engine.play,
                start_lap=request.start_lap,
                end_lap=request.end_lap
            )
            return {"status": "success", "message": "Replay started"}
        
        elif action == "pause":
            app_state.replay_engine.pause()
            return {"status": "success", "message": "Replay paused"}
        
        elif action == "resume":
            app_state.replay_engine.resume()
            return {"status": "success", "message": "Replay resumed"}
        
        elif action == "stop":
            app_state.replay_engine.stop()
            return {"status": "success", "message": "Replay stopped"}
        
        else:
            raise HTTPException(status_code=400, detail=f"Invalid action: {action}")
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/pit-strategy/{vehicle_id}", response_model=PitStrategyResponse)
async def get_pit_strategy(vehicle_id: int):
    """Get pit strategy prediction for a vehicle."""
    try:
        # Check if race is loaded
        if app_state.replay_engine.current_race_id is None:
            raise HTTPException(status_code=400, detail="No race loaded")
        
        # Get vehicle state
        vehicle_state = app_state.replay_engine.get_vehicle_state(vehicle_id)
        
        if vehicle_state is None:
            raise HTTPException(status_code=404, detail=f"Vehicle {vehicle_id} not found in current lap")
        
        # Check cache
        cache_key = f"{vehicle_id}_{vehicle_state['current_lap']}"
        if cache_key in app_state.predictions_cache:
            return app_state.predictions_cache[cache_key]
        
        # Predict strategy
        prediction = app_state.predict_pit_strategy(vehicle_state)
        
        response = PitStrategyResponse(
            vehicle_id=vehicle_id,
            current_lap=vehicle_state['current_lap'],
            **prediction
        )
        
        # Cache result
        app_state.predictions_cache[cache_key] = response
        
        return response
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analytics/{vehicle_id}", response_model=AnalyticsResponse)
async def get_analytics(vehicle_id: int):
    """Get detailed analytics for a vehicle."""
    try:
        # Check if race is loaded
        if app_state.replay_engine.current_race_id is None:
            raise HTTPException(status_code=400, detail="No race loaded")
        
        # Get vehicle state
        vehicle_state = app_state.replay_engine.get_vehicle_state(vehicle_id)
        
        if vehicle_state is None:
            raise HTTPException(status_code=404, detail=f"Vehicle {vehicle_id} not found in current lap")
        
        # Get pit strategy
        prediction = app_state.predict_pit_strategy(vehicle_state)
        
        pit_strategy = PitStrategyResponse(
            vehicle_id=vehicle_id,
            current_lap=vehicle_state['current_lap'],
            **prediction
        )
        
        return AnalyticsResponse(
            vehicle_id=vehicle_id,
            current_lap=vehicle_state['current_lap'],
            position=vehicle_state['position'],
            gap_to_leader=vehicle_state['gap_to_leader'],
            tire_age_laps=vehicle_state['tire_age_laps'],
            stint_number=vehicle_state['stint_number'],
            estimated_fuel_laps=vehicle_state['estimated_fuel_laps'],
            degradation_rate=vehicle_state['degradation_rate'],
            recent_lap_times=vehicle_state['recent_lap_times'],
            pit_strategy=pit_strategy
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/events/recent")
async def get_recent_events(limit: int = 20):
    """Get recent replay events."""
    events = app_state.event_history[-limit:]
    return {
        "events": events,
        "total": len(events)
    }


@app.get("/api/leaderboard")
async def get_leaderboard():
    """Get current race leaderboard."""
    try:
        if app_state.replay_engine.current_race_id is None:
            raise HTTPException(status_code=400, detail="No race loaded")
        
        current_lap = app_state.replay_engine.current_lap
        lap_data = app_state.replay_engine.get_lap_data(current_lap)
        
        # Sort by position
        leaderboard = sorted(lap_data, key=lambda x: x['position'] if x['position'] else 999)
        
        return {
            "lap": current_lap,
            "total_laps": app_state.replay_engine.total_laps,
            "leaderboard": [
                {
                    "position": car['position'],
                    "car_number": car['car_number'],
                    "gap_to_leader": car['gap_to_leader'],
                    "tire_age_laps": car['tire_age_laps'],
                    "in_pit": car['pit_label']
                }
                for car in leaderboard
            ]
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "models_loaded": True,
        "replay_engine_ready": True,
        "timestamp": datetime.now().isoformat()
    }


# ============================================================================
# STARTUP/SHUTDOWN
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Run on application startup."""
    print("=" * 80)
    print("TOYOTA GR CUP PIT STRATEGY API")
    print("=" * 80)
    print("\nAPI is ready!")
    print("\nEndpoints:")
    print("  - GET  /api/race/status")
    print("  - GET  /api/race/available")
    print("  - POST /api/race/load")
    print("  - POST /api/race/control")
    print("  - GET  /api/pit-strategy/{vehicle_id}")
    print("  - GET  /api/analytics/{vehicle_id}")
    print("  - GET  /api/leaderboard")
    print("  - GET  /api/events/recent")
    print("\nDocs: http://localhost:8000/docs")
    print("=" * 80)


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown."""
    print("\nShutting down API...")
    if app_state.replay_engine.is_playing:
        app_state.replay_engine.stop()


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
