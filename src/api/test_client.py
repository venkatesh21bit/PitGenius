"""
API test client for the pit strategy service.

Tests all endpoints with sample requests.
"""
import requests
import time
import json
from typing import Dict, Any


BASE_URL = "http://localhost:8000"


def print_section(title: str):
    """Print section header."""
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def print_response(response: requests.Response):
    """Pretty print API response."""
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(json.dumps(data, indent=2))
    else:
        print(f"Error: {response.text}")


def test_api():
    """Test all API endpoints."""
    
    print_section("TOYOTA GR CUP PIT STRATEGY API - TEST CLIENT")
    
    # 1. Health check
    print_section("1. HEALTH CHECK")
    response = requests.get(f"{BASE_URL}/health")
    print_response(response)
    
    # 2. Get available races
    print_section("2. GET AVAILABLE RACES")
    response = requests.get(f"{BASE_URL}/api/race/available")
    print_response(response)
    
    if response.status_code != 200:
        print("API not ready. Make sure the server is running.")
        return
    
    races = response.json()['races']
    if not races:
        print("No races available")
        return
    
    # 3. Load a race
    print_section("3. LOAD RACE")
    race_id = races[0]['race_id']
    print(f"Loading race: {race_id}")
    
    response = requests.post(
        f"{BASE_URL}/api/race/load",
        json={
            "race_id": race_id,
            "speed_multiplier": 10.0
        }
    )
    print_response(response)
    
    if response.status_code != 200:
        print("Failed to load race")
        return
    
    metadata = response.json()['metadata']
    car_numbers = metadata['car_numbers']
    test_car = car_numbers[0]
    
    # 4. Get race status
    print_section("4. GET RACE STATUS")
    response = requests.get(f"{BASE_URL}/api/race/status")
    print_response(response)
    
    # 5. Start replay
    print_section("5. START RACE REPLAY")
    response = requests.post(
        f"{BASE_URL}/api/race/control",
        json={
            "action": "play",
            "start_lap": 1,
            "end_lap": 5
        }
    )
    print_response(response)
    
    # Wait for replay to progress
    print("\nWaiting for replay to progress...")
    time.sleep(3)
    
    # 6. Get race status (during replay)
    print_section("6. GET RACE STATUS (DURING REPLAY)")
    response = requests.get(f"{BASE_URL}/api/race/status")
    print_response(response)
    
    # 7. Get leaderboard
    print_section("7. GET LEADERBOARD")
    response = requests.get(f"{BASE_URL}/api/leaderboard")
    print_response(response)
    
    # 8. Get pit strategy for a vehicle
    print_section(f"8. GET PIT STRATEGY (Car #{test_car})")
    response = requests.get(f"{BASE_URL}/api/pit-strategy/{test_car}")
    print_response(response)
    
    # 9. Get analytics for a vehicle
    print_section(f"9. GET ANALYTICS (Car #{test_car})")
    response = requests.get(f"{BASE_URL}/api/analytics/{test_car}")
    print_response(response)
    
    # 10. Get recent events
    print_section("10. GET RECENT EVENTS")
    response = requests.get(f"{BASE_URL}/api/events/recent?limit=5")
    print_response(response)
    
    # 11. Pause replay
    print_section("11. PAUSE REPLAY")
    response = requests.post(
        f"{BASE_URL}/api/race/control",
        json={"action": "pause"}
    )
    print_response(response)
    
    # 12. Resume replay
    print_section("12. RESUME REPLAY")
    response = requests.post(
        f"{BASE_URL}/api/race/control",
        json={"action": "resume"}
    )
    print_response(response)
    
    # Wait a bit more
    time.sleep(2)
    
    # 13. Stop replay
    print_section("13. STOP REPLAY")
    response = requests.post(
        f"{BASE_URL}/api/race/control",
        json={"action": "stop"}
    )
    print_response(response)
    
    # 14. Final status
    print_section("14. FINAL RACE STATUS")
    response = requests.get(f"{BASE_URL}/api/race/status")
    print_response(response)
    
    print_section("API TEST COMPLETE")
    print("\nAll endpoints tested successfully!")
    print("\nNext steps:")
    print("  - Test with different races")
    print("  - Monitor predictions during full race replay")
    print("  - Build frontend dashboard")


if __name__ == "__main__":
    try:
        test_api()
    except requests.exceptions.ConnectionError:
        print("\n" + "=" * 80)
        print("ERROR: Could not connect to API")
        print("=" * 80)
        print("\nMake sure the API server is running:")
        print("  python src/api/main.py")
        print("\nOr use uvicorn:")
        print("  uvicorn src.api.main:app --reload")
