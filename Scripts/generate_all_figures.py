#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Generate All Figures

This script runs all figure generation scripts in sequence.
All figures will be saved to ../Figures/
"""

import subprocess
import sys
import time
from pathlib import Path

# List of figure scripts to run
# Note: fig4 and fig6 may require additional data files from Scripts_original
FIGURE_SCRIPTS = [
    "fig5_Impacts.py",
    "fig10_StepPar.py",
    "fig12_SedPlot.py",
]

# Optional scripts (may need additional files)
OPTIONAL_SCRIPTS = [
    "fig4_Inclination.py",
    "fig6_BlueshiftSkew.py",
]


def run_script(script_name):
    """Run a single figure generation script"""
    print(f"\n{'='*70}")
    print(f"Running: {script_name}")
    print(f"{'='*70}\n")
    
    start_time = time.time()
    
    try:
        result = subprocess.run(
            [sys.executable, script_name],
            cwd=Path(__file__).parent,
            check=True,
            capture_output=False,
            text=True
        )
        
        elapsed = time.time() - start_time
        print(f"\n✅ {script_name} completed in {elapsed:.1f} seconds")
        return True
        
    except subprocess.CalledProcessError as e:
        elapsed = time.time() - start_time
        print(f"\n❌ {script_name} failed after {elapsed:.1f} seconds")
        print(f"Error: {e}")
        return False
    except KeyboardInterrupt:
        print(f"\n⚠️  Interrupted by user")
        return False


def main(include_optional=False):
    """Run all figure generation scripts"""
    print("="*70)
    print("BLUESHIFTS FIGURE GENERATION")
    print("="*70)
    
    scripts_to_run = FIGURE_SCRIPTS.copy()
    if include_optional:
        scripts_to_run.extend(OPTIONAL_SCRIPTS)
        print(f"\nGenerating {len(scripts_to_run)} figures (including optional)...")
    else:
        print(f"\nGenerating {len(scripts_to_run)} core figures...")
        print(f"(Run with --all to include optional figures)")
    
    print(f"Output directory: {Path(__file__).parent.parent / 'Figures'}")
    
    total_start = time.time()
    results = {}
    
    for script in scripts_to_run:
        success = run_script(script)
        results[script] = success
        
        # Don't stop on error if running optional scripts
        if not success and not include_optional:
            print(f"\n⚠️  Stopping due to error in {script}")
            break
    
    # Summary
    total_elapsed = time.time() - total_start
    print(f"\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}\n")
    
    successful = sum(results.values())
    total = len(results)
    
    for script, success in results.items():
        status = "✅" if success else "❌"
        print(f"{status} {script}")
    
    print(f"\n{successful}/{total} figures generated successfully")
    print(f"Total time: {total_elapsed:.1f} seconds")
    
    if successful == total:
        print("\n🎉 All figures generated successfully!")
        return 0
    else:
        print("\n⚠️  Some figures failed to generate")
        return 1


if __name__ == "__main__":
    include_optional = "--all" in sys.argv
    sys.exit(main(include_optional=include_optional))

