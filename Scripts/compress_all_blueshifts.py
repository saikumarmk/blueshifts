#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
compress_all_blueshifts.py

Batch compress all blueshifts data directories
"""

import subprocess
import sys
from pathlib import Path

# Define all directories to compress
DIRECTORIES = [
    {
        "path": "blueshifts/Data/sed_change",
        "category": "sed_change",
        "output": "blueshifts_sed_change.h5",
    },
    {
        "path": "blueshifts/Data/impacts",
        "category": "impacts",
        "output": "blueshifts_impacts.h5",
    },
    {
        "path": "blueshifts/Data/steppar_specs_alpha1",
        "category": "steppar",
        "output": "blueshifts_steppar_alpha1.h5",
    },
    {
        "path": "blueshifts/Data/alpha0.5",
        "category": "alpha0.5",
        "output": "blueshifts_alpha0.5.h5",
    },
    {
        "path": "blueshifts/Data/alpha1",
        "category": "alpha1",
        "output": "blueshifts_alpha1.h5",
    },
    {
        "path": "blueshifts/Data/alpha1.5",
        "category": "alpha1.5",
        "output": "blueshifts_alpha1.5.h5",
    },
]


def compress_directory(dir_info, verify=False, samples=3):
    """Compress a single directory"""
    print(f"\n{'='*70}")
    print(f"Compressing: {dir_info['path']}")
    print(f"Output: {dir_info['output']}")
    print(f"{'='*70}\n")
    
    # Build command
    cmd = [
        "python3.13",
        "src/blueshifts_compressor.py",
        dir_info["path"],
        "--category", dir_info["category"],
        "-o", dir_info["output"],
        "--compression", "9",
    ]
    
    if verify:
        cmd.extend(["--verify", "--samples", str(samples)])
    
    # Run compression
    try:
        result = subprocess.run(cmd, check=True)
        print(f"\n✓ Successfully compressed {dir_info['path']}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"\n✗ Failed to compress {dir_info['path']}")
        print(f"Error: {e}")
        return False


def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Batch compress all blueshifts data directories",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Compress all directories (no verification)
  python compress_all_blueshifts.py
  
  # Compress all with verification
  python compress_all_blueshifts.py --verify
  
  # Compress specific directories only
  python compress_all_blueshifts.py --only sed_change impacts
  
  # Dry run (show what would be done)
  python compress_all_blueshifts.py --dry-run
        """
    )
    
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify each archive after creation"
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=3,
        help="Number of samples to verify (default: 3)"
    )
    parser.add_argument(
        "--only",
        nargs="+",
        help="Only compress specific categories (e.g., sed_change impacts)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be done without actually compressing"
    )
    
    args = parser.parse_args()
    
    # Filter directories if --only specified
    dirs_to_compress = DIRECTORIES
    if args.only:
        dirs_to_compress = [d for d in DIRECTORIES if d["category"] in args.only]
    
    if len(dirs_to_compress) == 0:
        print("ERROR: No directories to compress!")
        sys.exit(1)
    
    print(f"\n{'='*70}")
    print(f"Blueshifts Batch Compression")
    print(f"{'='*70}")
    print(f"\nDirectories to compress: {len(dirs_to_compress)}")
    
    total_original = 0
    total_compressed = 0
    
    for i, dir_info in enumerate(dirs_to_compress):
        print(f"\n[{i+1}/{len(dirs_to_compress)}] {dir_info['category']}")
        print(f"  Path: {dir_info['path']}")
        print(f"  Output: {dir_info['output']}")
        
        # Check if input directory exists
        input_path = Path(dir_info['path'])
        if not input_path.exists():
            print(f"  WARNING: Directory not found, skipping")
            continue
        
        # Get size info
        spec_files = list(input_path.glob("*.spec"))
        if len(spec_files) == 0:
            print(f"  WARNING: No .spec files found, skipping")
            continue
        
        original_size = sum(f.stat().st_size for f in spec_files)
        total_original += original_size
        print(f"  Files: {len(spec_files)}")
        print(f"  Size: {original_size / 1e6:.2f} MB")
    
    print(f"\nTotal original size: {total_original / 1e6:.2f} MB")
    print(f"Estimated compressed: {total_original / 5 / 1e6:.2f} MB (~5× compression)")
    print(f"Estimated space saved: {total_original * 0.8 / 1e6:.2f} MB")
    
    if args.dry_run:
        print("\n[DRY RUN] Would compress the above directories")
        return
    
    # Ask for confirmation
    print("\nProceed with compression? [y/N] ", end="")
    response = input().strip().lower()
    
    if response not in ['y', 'yes']:
        print("Aborted.")
        return
    
    # Compress each directory
    results = []
    for i, dir_info in enumerate(dirs_to_compress):
        # Skip if directory doesn't exist or has no files
        input_path = Path(dir_info['path'])
        if not input_path.exists() or len(list(input_path.glob("*.spec"))) == 0:
            continue
        
        success = compress_directory(dir_info, verify=args.verify, samples=args.samples)
        results.append((dir_info['category'], success))
        
        # Get compressed size
        output_path = Path(dir_info['output'])
        if output_path.exists():
            compressed_size = output_path.stat().st_size
            total_compressed += compressed_size
    
    # Summary
    print(f"\n{'='*70}")
    print(f"Compression Summary")
    print(f"{'='*70}\n")
    
    successful = sum(1 for _, success in results if success)
    failed = len(results) - successful
    
    print(f"Successful: {successful}/{len(results)}")
    print(f"Failed: {failed}/{len(results)}")
    
    if total_compressed > 0:
        compression_ratio = total_original / total_compressed
        space_saved = total_original - total_compressed
        
        print(f"\nTotal original size:   {total_original / 1e6:.2f} MB")
        print(f"Total compressed size: {total_compressed / 1e6:.2f} MB")
        print(f"Compression ratio:     {compression_ratio:.1f}×")
        print(f"Space saved:           {space_saved / 1e6:.2f} MB ({100*space_saved/total_original:.1f}%)")
    
    print("\nDone!")
    
    # List output files
    print("\nOutput files:")
    for dir_info in dirs_to_compress:
        output_path = Path(dir_info['output'])
        if output_path.exists():
            size = output_path.stat().st_size / 1e6
            print(f"  ✓ {dir_info['output']:40s} ({size:6.2f} MB)")


if __name__ == "__main__":
    main()


