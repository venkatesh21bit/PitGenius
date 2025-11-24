"""
Start the FastAPI server for pit strategy predictions.

Usage:
    python run_api.py [--host HOST] [--port PORT] [--reload]
"""
import uvicorn
import argparse


def main():
    parser = argparse.ArgumentParser(description="Start Toyota GR Cup Pit Strategy API")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind to")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    
    args = parser.parse_args()
    
    print("=" * 80)
    print("STARTING TOYOTA GR CUP PIT STRATEGY API")
    print("=" * 80)
    print(f"\nHost: {args.host}")
    print(f"Port: {args.port}")
    print(f"Reload: {args.reload}")
    print(f"\nAPI will be available at: http://{args.host}:{args.port}")
    print(f"Documentation: http://{args.host}:{args.port}/docs")
    print("\nPress Ctrl+C to stop the server")
    print("=" * 80 + "\n")
    
    uvicorn.run(
        "src.api.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level="info"
    )


if __name__ == "__main__":
    main()
