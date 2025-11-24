"""
Data discovery utility to locate all race data files in the dataset directory.
"""
import os
from pathlib import Path
from typing import Dict, List
import json


def find_files_by_pattern(root_dir: Path, pattern: str) -> List[Path]:
    """
    Recursively find files matching a pattern.
    
    Args:
        root_dir: Root directory to search
        pattern: Glob pattern to match files
        
    Returns:
        List of matching file paths
    """
    return list(root_dir.rglob(pattern))


def discover_dataset_files(dataset_dir: str) -> Dict[str, List[Path]]:
    """
    Discover all relevant data files in the dataset directory.
    
    Args:
        dataset_dir: Path to the dataset directory
        
    Returns:
        Dictionary with file categories and lists of paths
    """
    root = Path(dataset_dir)
    
    # Find all relevant files
    analysis_files = find_files_by_pattern(root, "23_AnalysisEnduranceWithSections*.CSV")
    weather_files = find_files_by_pattern(root, "26_Weather*.CSV")
    telemetry_files = find_files_by_pattern(root, "*telemetry*.csv")
    
    # Filter out __MACOSX directories
    analysis_files = [f for f in analysis_files if "__MACOSX" not in str(f)]
    weather_files = [f for f in weather_files if "__MACOSX" not in str(f)]
    telemetry_files = [f for f in telemetry_files if "__MACOSX" not in str(f)]
    
    return {
        "analysis": sorted(analysis_files),
        "weather": sorted(weather_files),
        "telemetry": sorted(telemetry_files)
    }


def extract_metadata_from_path(file_path: Path) -> Dict[str, str]:
    """
    Extract track and race metadata from file path.
    
    Args:
        file_path: Path to the data file
        
    Returns:
        Dictionary with track, race, and event metadata
    """
    parts = file_path.parts
    
    # Find track name (parent directory)
    track = None
    for i, part in enumerate(parts):
        if part == "dataset" and i + 1 < len(parts):
            track = parts[i + 1]
            break
    
    # Extract race number from filename
    filename = file_path.name
    race = "R1" if "Race 1" in filename or "R1_" in filename else "R2"
    
    return {
        "track": track if track else "unknown",
        "race": race,
        "filename": filename,
        "path": str(file_path)
    }


def print_discovery_summary(files: Dict[str, List[Path]]):
    """Print a summary of discovered files."""
    print("=" * 80)
    print("DATA DISCOVERY SUMMARY")
    print("=" * 80)
    
    for category, file_list in files.items():
        print(f"\n{category.upper()} FILES: {len(file_list)}")
        print("-" * 80)
        
        # Group by track
        tracks = {}
        for f in file_list:
            meta = extract_metadata_from_path(f)
            track_key = meta["track"]
            if track_key not in tracks:
                tracks[track_key] = []
            tracks[track_key].append(meta)
        
        for track, metas in sorted(tracks.items()):
            print(f"  {track}: {len(metas)} files")
            for meta in metas:
                size_mb = Path(meta["path"]).stat().st_size / (1024 * 1024)
                print(f"    - {meta['race']}: {meta['filename']} ({size_mb:.2f} MB)")
    
    print("\n" + "=" * 80)


if __name__ == "__main__":
    # Run discovery
    dataset_dir = r"c:\Users\91902\Documents\Other_Projects\Toyoto_hack_the_track\dataset"
    files = discover_dataset_files(dataset_dir)
    print_discovery_summary(files)
    
    # Save manifest
    manifest = {
        category: [str(f) for f in file_list]
        for category, file_list in files.items()
    }
    
    output_path = Path(dataset_dir).parent / "data" / "raw" / "file_manifest.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, "w") as f:
        json.dump(manifest, f, indent=2)
    
    print(f"\nManifest saved to: {output_path}")
