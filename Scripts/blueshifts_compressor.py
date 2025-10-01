#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
blueshifts_compressor.py

Convert AGN disc wind simulation .spec files to optimized HDF5 format
Adapted from SKIRTOR compressor for blueshifts data
"""

import h5py
import numpy as np
from pathlib import Path
import re
from tqdm import tqdm
import sys
import astropy.io.ascii as io


def parse_sed_variation_filename(filename):
    """
    Extract parameters from sed_change filename
    Examples: 
        run47.spec -> run=47, sed_type='fiducial'
        run47_meanqso.spec -> run=47, sed_type='meanqso'
        run128_aniso.spec -> run=128, sed_type='aniso'
    """
    # First try pattern with SED type
    pattern = r"run(\d+)_([\w]+)\.spec"
    match = re.match(pattern, filename)
    
    if match:
        return {
            "run": int(match.group(1)),
            "sed_type": match.group(2),
        }
    
    # Try pattern without SED type (fiducial model)
    pattern = r"run(\d+)\.spec"
    match = re.match(pattern, filename)
    
    if match:
        return {
            "run": int(match.group(1)),
            "sed_type": "fiducial",
        }
    
    return None


def parse_parameter_filename(filename):
    """
    Extract parameters from parameter variation filename
    Examples:
        run128_alpha0.5.spec -> run=128, param='alpha', value=0.5
        run128_diskmax_3e16.spec -> run=128, param='diskmax', value=3e16
        run128_nodisk.spec -> run=128, param='nodisk', value='nodisk'
        run128_vinf1.5_noup.spec -> run=128, param='vinf', value=1.5, modifier='noup'
    """
    patterns = {
        "alpha": r"run(\d+)_alpha([\d.]+)\.spec",
        "diskmax": r"run(\d+)_diskmax_?([\deE+-]+)\.spec",  # Underscore optional
        "omega": r"run(\d+)_omega(\d+p\d+)\.spec",
        "vinf_modifier": r"run(\d+)_vinf([\d.]+)_([\w]+)\.spec",  # With modifier (noup, savewind, etc.)
        "vinf": r"run(\d+)_vinf([\d.]+)\.spec",
        "mdotw": r"run(\d+)_mdotw([\d.]+)\.spec",
        "rv": r"run(\d+)_rv_?([\deE+-]+)\.spec",  # Underscore optional
        "nodisk": r"run(\d+)_(nodisk|nodisc)\.spec",
    }
    
    for param_name, pattern in patterns.items():
        match = re.match(pattern, filename)
        if match:
            run = int(match.group(1))
            value_str = match.group(2)
            
            # Check if there's a modifier (for vinf_modifier pattern)
            modifier = None
            if param_name == "vinf_modifier" and len(match.groups()) >= 3:
                modifier = match.group(3)
                param_name = "vinf"  # Normalize to just "vinf"
            
            # Handle special cases
            if param_name == "nodisk":
                value = value_str  # Keep as string
            elif 'p' in value_str:  # Format like "0p5" = 0.5
                value = float(value_str.replace('p', '.'))
            elif 'e' in value_str.lower():  # Scientific notation
                value = float(value_str)
            else:
                try:
                    value = float(value_str)
                except ValueError:
                    value = value_str  # Keep as string if can't convert
            
            result = {
                "run": run,
                "varied_param": param_name,
                "varied_value": value,
            }
            
            # Add modifier if present
            if modifier:
                result["modifier"] = modifier
            
            return result
    
    return None


def parse_main_grid_filename(filename):
    """
    Extract parameters from main grid filename
    Example: run47_thmin45_rv1e19_vinf1p0_mdotw5p0.spec
    """
    pattern = r"run(\d+)_thmin(\d+)_rv([\deE+-]+)_vinf([\d.p]+)_mdotw([\d.p]+)\.spec"
    match = re.match(pattern, filename)
    
    if not match:
        return None
    
    def parse_decimal(s):
        """Convert '1p0' -> 1.0"""
        return float(s.replace('p', '.'))
    
    return {
        "run": int(match.group(1)),
        "thmin": int(match.group(2)),
        "rv": float(match.group(3)),
        "vinf": parse_decimal(match.group(4)),
        "mdotw": parse_decimal(match.group(5)),
    }


def parse_filename(filename, category="sed_change"):
    """
    Parse filename based on category
    """
    if category == "sed_change" or category == "impacts":
        return parse_sed_variation_filename(filename)
    elif category == "steppar" or category == "parameter_study":
        # Try parameter patterns first
        result = parse_parameter_filename(filename)
        if result:
            return result
        # Try sed variation (for fiducial models like run128.spec)
        result = parse_sed_variation_filename(filename)
        if result:
            return result
        # Fallback to main grid
        return parse_main_grid_filename(filename)
    elif category.startswith("alpha"):
        # Alpha directories can have parameter variations too (diskmax, nodisk, etc.)
        # Try main grid first (most common)
        result = parse_main_grid_filename(filename)
        if result:
            return result
        # Try parameter variations
        result = parse_parameter_filename(filename)
        if result:
            return result
        # Try sed variation (for fiducial models)
        return parse_sed_variation_filename(filename)
    else:
        # Try all patterns
        for parser in [parse_sed_variation_filename, parse_parameter_filename, parse_main_grid_filename]:
            result = parser(filename)
            if result:
                return result
    
    return None


def read_spec_file(filepath):
    """
    Read a .spec file and extract wavelength, angles, and flux data
    
    Returns:
        wavelength: array of wavelengths
        angles: array of viewing angles
        flux_data: 2D array [n_wavelengths, n_angles]
        metadata: dict with header information
    """
    # Read the file (let astropy auto-detect format, just like the scripts do)
    s = io.read(filepath)
    
    # Extract wavelength
    wavelength = s["Lambda"].data
    
    # Find angle columns (A05P0.50, A10P0.50, etc.)
    angle_cols = sorted([col for col in s.colnames if col.startswith("A") and "P" in col])
    
    if len(angle_cols) == 0:
        raise ValueError(f"No angle columns found in {filepath}")
    
    # Extract angles from column names (A15P0.50 -> 15)
    angles = np.array([int(col.split('P')[0][1:]) for col in angle_cols])
    
    # Extract flux data
    n_wavelengths = len(wavelength)
    n_angles = len(angles)
    flux_data = np.zeros((n_wavelengths, n_angles), dtype='float32')
    
    for i, col in enumerate(angle_cols):
        flux_data[:, i] = s[col].data.astype('float32')
    
    # Extract metadata from comments if available
    metadata = {}
    with open(filepath, 'r') as f:
        for line in f:
            if line.startswith('# Git commit hash'):
                metadata['git_hash'] = line.split()[-1]
            elif line.startswith('# Date'):
                metadata['date'] = line.replace('# Date\t', '').strip()
            elif line.startswith('# Python Version'):
                metadata['python_version'] = line.replace('# Python Version ', '').strip()
    
    return wavelength, angles, flux_data, metadata


def create_blueshifts_hdf5(
    input_dir, 
    output_file="blueshifts_compressed.h5",
    category="sed_change",
    compression_level=9
):
    """
    Convert blueshifts .spec files to optimized flat HDF5 structure

    Parameters:
    -----------
    input_dir : str or Path
        Directory containing .spec files
    output_file : str
        Output HDF5 filename
    category : str
        Category name (sed_change, impacts, alpha0.5, etc.)
    compression_level : int
        GZIP compression level (0-9, higher = better compression but slower)
    """

    input_path = Path(input_dir)
    spec_files = sorted(list(input_path.glob("*.spec")))

    if len(spec_files) == 0:
        print(f"ERROR: No .spec files found in {input_dir}")
        sys.exit(1)

    print(f"Found {len(spec_files)} .spec files")
    print(f"Creating optimized HDF5 archive: {output_file}")
    print(f"Category: {category}")

    # First pass: determine dimensions and collect valid files
    valid_files = []
    param_list = []
    wavelength_data = None
    angles_data = None
    metadata_list = []

    print("\nScanning files...")
    for spec_file in tqdm(spec_files, desc="Validating files"):
        params = parse_filename(spec_file.name, category=category)

        if params is None:
            print(f"WARNING: Could not parse filename: {spec_file.name}")
            continue

        try:
            wavelength, angles, flux_data, metadata = read_spec_file(spec_file)

            # Store wavelength and angles from first file
            if wavelength_data is None:
                wavelength_data = wavelength
                angles_data = angles

            # Verify consistency
            if not np.allclose(wavelength, wavelength_data, rtol=1e-5):
                print(f"WARNING: Wavelength mismatch in {spec_file.name}")
                continue
            
            if not np.array_equal(angles, angles_data):
                print(f"WARNING: Angle mismatch in {spec_file.name}")
                continue

            valid_files.append(spec_file)
            param_list.append(params)
            metadata_list.append(metadata)

        except Exception as e:
            print(f"WARNING: Error reading {spec_file.name}: {e}")
            continue

    n_models = len(valid_files)
    n_wavelengths = len(wavelength_data)
    n_angles = len(angles_data)

    print(f"\nValid models: {n_models}")
    print(f"Wavelength points: {n_wavelengths}")
    print(f"Viewing angles: {n_angles}")
    print(f"Creating optimized structure...")

    # Create HDF5 file with optimized structure
    with h5py.File(output_file, "w") as f:

        # Store wavelength grid once
        wl_ds = f.create_dataset(
            "wavelength",
            data=wavelength_data.astype("float32"),
            compression="gzip",
            compression_opts=compression_level,
        )
        wl_ds.attrs["units"] = "Angstroms"
        wl_ds.attrs["description"] = "Wavelength grid (same for all models)"
        wl_ds.attrs["range"] = f"{wavelength_data[0]:.1f} - {wavelength_data[-1]:.1f} Angstroms"

        # Store viewing angles
        ang_ds = f.create_dataset(
            "angles",
            data=angles_data.astype("float32"),
            compression="gzip",
            compression_opts=compression_level,
        )
        ang_ds.attrs["units"] = "degrees"
        ang_ds.attrs["description"] = "Viewing angles from pole (0=face-on, 90=edge-on)"

        # Create single 3D array for all flux data
        print(
            f"Creating flux array: shape=({n_models}, {n_wavelengths}, {n_angles})"
        )
        flux_dataset = f.create_dataset(
            "fluxes",
            shape=(n_models, n_wavelengths, n_angles),
            dtype="float32",
            compression="gzip",
            compression_opts=compression_level,
            chunks=(1, n_wavelengths, n_angles),  # Chunk by individual model
        )

        flux_dataset.attrs["units"] = "erg/s/cm^2/A"
        flux_dataset.attrs["description"] = "F_lambda spectrum at 100 parsecs"

        # Load and store all flux data
        print("Loading flux data...")
        for idx, spec_file in enumerate(tqdm(valid_files, desc="Processing models")):
            wavelength, angles, flux_data, metadata = read_spec_file(spec_file)
            flux_dataset[idx] = flux_data

        # Create parameter lookup table
        print("Creating parameter lookup table...")
        
        # Determine parameter dtype based on what we have
        first_params = param_list[0]
        dtype_list = []
        
        # Common parameters - use S (bytes) instead of U (unicode) for HDF5 compatibility
        dtype_list.append(("filename", "S64"))
        
        for key in sorted(first_params.keys()):
            # Check all values to determine the appropriate type
            all_values = [p.get(key) for p in param_list]
            
            # Check if any are strings (after filtering None)
            has_strings = any(isinstance(v, str) for v in all_values if v is not None)
            has_floats = any(isinstance(v, float) for v in all_values if v is not None)
            has_ints = any(isinstance(v, int) for v in all_values if v is not None)
            
            if has_strings:
                # String type - determine max length
                max_len = max((len(str(v)) for v in all_values if v is not None), default=10)
                max_len = max(max_len, 10)  # Minimum 10 chars
                dtype_list.append((key, f"S{max_len}"))
            elif has_floats:
                dtype_list.append((key, "f8"))
            elif has_ints:
                dtype_list.append((key, "i4"))
            else:
                # Default to string
                dtype_list.append((key, "S32"))
        
        param_dtype = np.dtype(dtype_list)
        
        # Create array with filenames (encode strings to bytes for HDF5)
        param_array_list = []
        for i, (params, spec_file) in enumerate(zip(param_list, valid_files)):
            row = [spec_file.name.encode('utf-8')]  # Start with filename as bytes
            for key in sorted(first_params.keys()):
                val = params.get(key)
                
                # Determine expected type from dtype_list
                dtype_name = next((dt[1] for dt in dtype_list if dt[0] == key), None)
                
                if dtype_name and dtype_name.startswith('S'):
                    # String type - encode to bytes
                    if val is None:
                        row.append(b'')
                    elif isinstance(val, str):
                        row.append(val.encode('utf-8'))
                    else:
                        row.append(str(val).encode('utf-8'))
                elif dtype_name and dtype_name.startswith('f'):
                    # Float type
                    if val is None:
                        row.append(0.0)
                    else:
                        row.append(float(val))
                elif dtype_name and dtype_name.startswith('i'):
                    # Int type
                    if val is None:
                        row.append(0)
                    else:
                        row.append(int(val))
                else:
                    # Fallback
                    row.append(val if val is not None else b'')
            param_array_list.append(tuple(row))
        
        param_array = np.array(param_array_list, dtype=param_dtype)

        param_ds = f.create_dataset(
            "parameters",
            data=param_array,
            compression="gzip",
            compression_opts=compression_level,
        )

        param_ds.attrs["description"] = "Model parameters for each flux array entry"

        # Store metadata
        f.attrs["category"] = category
        f.attrs["n_models"] = n_models
        f.attrs["description"] = f"AGN disc wind models - {category}"
        f.attrs["source"] = "https://github.com/jhmatthews/blueshifts"
        f.attrs["reference"] = "Matthews et al. 2023, MNRAS, arXiv:2309.14434"
        f.attrs["distance"] = "100 parsecs"
        f.attrs["storage_format"] = "optimized_flat"
        
        # Store git hash if available
        if metadata_list and 'git_hash' in metadata_list[0]:
            f.attrs["git_commit"] = metadata_list[0]['git_hash']

        # Store unique parameter values for sliders
        param_values = {}
        for key in first_params.keys():
            if key == "filename":
                continue
            unique_vals = set(p.get(key) for p in param_list if p.get(key) is not None)
            
            # Check type and sort appropriately
            if unique_vals:
                first_val = next(iter(unique_vals))
                try:
                    # Try sorting (works for same types)
                    unique_vals = sorted(unique_vals)
                except TypeError:
                    # Mixed types - convert to strings for storage
                    unique_vals = sorted([str(v) for v in unique_vals])
                
                # Convert to appropriate type for storage
                if isinstance(first_val, (int, float, np.number)):
                    param_values[key] = unique_vals
                else:
                    # Store strings as list attribute
                    param_values[key] = [str(v) for v in unique_vals]
            else:
                param_values[key] = []

        # Store as attributes
        for key, values in param_values.items():
            try:
                f.attrs[f"{key}_values"] = values
            except:
                # If it fails, store as string
                f.attrs[f"{key}_values"] = str(values)

        print(f"\nParameter ranges:")
        for key, values in param_values.items():
            print(f"  {key}: {values}")

    # Calculate compression statistics
    original_size = sum(f.stat().st_size for f in valid_files)
    compressed_size = Path(output_file).stat().st_size
    compression_ratio = original_size / compressed_size

    print(f"\n{'='*60}")
    print(f"Conversion complete!")
    print(f"{'='*60}")
    print(f"Original size:     {original_size / 1e6:.2f} MB")
    print(f"Compressed size:   {compressed_size / 1e6:.2f} MB")
    print(f"Compression ratio: {compression_ratio:.1f}x")
    print(
        f"Space saved:       {(original_size - compressed_size) / 1e6:.2f} MB ({100*(1-1/compression_ratio):.1f}%)"
    )
    print(f"Output file:       {output_file}")


def verify_hdf5(hdf5_file, input_dir, n_samples=5):
    """
    Verify the optimized HDF5 by comparing against original files
    """

    print(f"\n{'='*60}")
    print(f"Verifying {hdf5_file}")
    print(f"{'='*60}")

    with h5py.File(hdf5_file, "r") as f:
        print(f"\nMetadata:")
        print(f"  Category: {f.attrs['category']}")
        print(f"  Models: {f.attrs['n_models']}")
        print(f"  Storage format: {f.attrs['storage_format']}")

        print(f"\nDatasets:")
        print(
            f"  Wavelength: shape={f['wavelength'].shape}, dtype={f['wavelength'].dtype}"
        )
        print(
            f"  Angles: shape={f['angles'].shape}, dtype={f['angles'].dtype}"
        )
        print(f"  Fluxes: shape={f['fluxes'].shape}, dtype={f['fluxes'].dtype}")
        print(
            f"  Parameters: shape={f['parameters'].shape}, dtype={f['parameters'].dtype}"
        )

        # Verify random samples
        print(f"\nVerifying {n_samples} random samples...")

        n_models = f.attrs["n_models"]
        sample_indices = np.random.choice(
            n_models, min(n_samples, n_models), replace=False
        )

        params = f["parameters"][:]
        wavelength = f["wavelength"][:]
        angles = f["angles"][:]

        input_path = Path(input_dir)

        for idx in sample_indices:
            filename = params[idx]["filename"]
            # Decode bytes to string if necessary
            if isinstance(filename, bytes):
                filename = filename.decode('utf-8')
            filepath = input_path / filename

            if not filepath.exists():
                print(f"WARNING: Original file not found: {filename}")
                continue

            # Load original
            _, _, flux_orig, _ = read_spec_file(filepath)

            # Load from HDF5
            flux_h5 = f["fluxes"][idx]

            # Compare
            if not np.allclose(flux_orig, flux_h5, rtol=1e-5):
                max_diff = np.max(np.abs(flux_orig - flux_h5))
                print(f"ERROR: Data mismatch for {filename}, max diff = {max_diff}")
                return False

            print(f"✓ {filename}")

        print(f"\n✓ All {n_samples} samples verified successfully!")
        return True


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Convert blueshifts .spec files to optimized HDF5 format",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Compress sed_change directory
  python blueshifts_compressor.py blueshifts/Data/sed_change --category sed_change
  
  # Compress with verification
  python blueshifts_compressor.py blueshifts/Data/sed_change --category sed_change --verify
  
  # Compress alpha0.5 directory
  python blueshifts_compressor.py blueshifts/Data/alpha0.5 --category alpha0.5 -o blueshifts_alpha0.5.h5
        """,
    )

    parser.add_argument(
        "input_dir", type=str, help="Directory containing .spec files"
    )
    parser.add_argument(
        "-o",
        "--output",
        type=str,
        default=None,
        help="Output HDF5 filename (default: blueshifts_{category}.h5)",
    )
    parser.add_argument(
        "-c",
        "--compression",
        type=int,
        default=9,
        help="GZIP compression level 0-9 (default: 9)",
    )
    parser.add_argument(
        "--category",
        type=str,
        default="sed_change",
        help="Category name (sed_change, alpha0.5, alpha1, etc.)",
    )
    parser.add_argument(
        "--verify", action="store_true", help="Verify archive after creation"
    )
    parser.add_argument(
        "--samples",
        type=int,
        default=5,
        help="Number of samples to verify (default: 5)",
    )

    args = parser.parse_args()

    # Set default output filename if not specified
    if args.output is None:
        args.output = f"blueshifts_{args.category}.h5"

    # Create optimized archive
    create_blueshifts_hdf5(args.input_dir, args.output, args.category, args.compression)

    # Verify if requested
    if args.verify:
        verify_hdf5(args.output, args.input_dir, args.samples)

