#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
blueshifts_hdf5_loader.py

Drop-in replacement for astropy.io.ascii.read() for HDF5 compressed blueshifts data
Use this in existing scripts to seamlessly work with compressed data
"""

import h5py
import numpy as np
from pathlib import Path
from astropy.table import Table


class BlueshiftsHDF5Loader:
    """
    Helper class to load blueshifts data from HDF5 files
    
    Usage in existing scripts:
        # OLD WAY:
        import astropy.io.ascii as io
        s = io.read(f"{data_dir}/{filename}")
        
        # NEW WAY:
        from blueshifts_hdf5_loader import BlueshiftsHDF5Loader
        loader = BlueshiftsHDF5Loader("blueshifts_sed_change.h5")
        s = loader.read_spectrum("run47_aniso.spec")
    """
    
    def __init__(self, hdf5_file):
        """
        Initialize loader with HDF5 file
        
        Parameters:
            hdf5_file: path to HDF5 archive
        """
        self.hdf5_file = hdf5_file
        self._cache = {}
        
        # Load metadata
        with h5py.File(hdf5_file, "r") as f:
            self.wavelength = f["wavelength"][:]
            self.angles = f["angles"][:]
            self.parameters = f["parameters"][:]
            
            # Create filename lookup
            self.filename_to_idx = {}
            for i, param in enumerate(self.parameters):
                filename = param["filename"]
                if isinstance(filename, bytes):
                    filename = filename.decode('utf-8')
                self.filename_to_idx[filename] = i
    
    def read_spectrum(self, filename):
        """
        Read spectrum from HDF5, return astropy Table (like io.read())
        
        Parameters:
            filename: name of spectrum file (e.g., "run47_aniso.spec")
        
        Returns:
            astropy.table.Table with columns: Lambda, A05P0.50, A10P0.50, etc.
        """
        # Remove .spec extension if present
        if filename.endswith('.spec'):
            lookup_name = filename
        else:
            lookup_name = filename + '.spec'
        
        # Check cache
        if lookup_name in self._cache:
            return self._cache[lookup_name]
        
        # Find model index
        if lookup_name not in self.filename_to_idx:
            raise ValueError(f"File {lookup_name} not found in {self.hdf5_file}")
        
        idx = self.filename_to_idx[lookup_name]
        
        # Load flux data
        with h5py.File(self.hdf5_file, "r") as f:
            flux_data = f["fluxes"][idx]  # Shape: (n_wavelengths, n_angles)
        
        # Create table (matches original .spec file structure)
        table_data = {"Lambda": self.wavelength}
        
        # Add angle columns
        for i, angle in enumerate(self.angles):
            colname = f"A{int(angle):02d}P0.50"
            table_data[colname] = flux_data[:, i]
        
        table = Table(table_data)
        
        # Cache for future use
        self._cache[lookup_name] = table
        
        return table
    
    def list_files(self):
        """List all available spectrum files"""
        files = []
        for param in self.parameters:
            filename = param["filename"]
            if isinstance(filename, bytes):
                filename = filename.decode('utf-8')
            files.append(filename)
        return sorted(files)
    
    def query(self, **kwargs):
        """
        Query spectra by parameters
        
        Example:
            filenames = loader.query(run=47, sed_type='aniso')
        
        Returns:
            list of matching filenames
        """
        mask = np.ones(len(self.parameters), dtype=bool)
        
        for key, value in kwargs.items():
            if key in self.parameters.dtype.names:
                param_vals = self.parameters[key]
                # Handle bytes
                if isinstance(value, str):
                    value = value.encode('utf-8')
                mask &= (param_vals == value)
        
        matching_files = []
        for idx in np.where(mask)[0]:
            filename = self.parameters[idx]["filename"]
            if isinstance(filename, bytes):
                filename = filename.decode('utf-8')
            matching_files.append(filename)
        
        return sorted(matching_files)


def read_hdf5_spectrum(hdf5_file, filename):
    """
    Convenience function - read single spectrum from HDF5
    
    Parameters:
        hdf5_file: path to HDF5 archive
        filename: spectrum filename
    
    Returns:
        astropy.table.Table
    
    Example:
        s = read_hdf5_spectrum("blueshifts_sed_change.h5", "run47_aniso.spec")
    """
    loader = BlueshiftsHDF5Loader(hdf5_file)
    return loader.read_spectrum(filename)


# Example: Modified version of a blueshifts script function
def example_modified_script():
    """
    Example showing how to modify existing blueshifts scripts
    
    ORIGINAL CODE:
    --------------
    import astropy.io.ascii as io
    data_dir = "{}/sed_change/".format(g_DataDir)
    
    for filename in ["run47.spec", "run47_aniso.spec"]:
        s = io.read(f"{data_dir}/{filename}")
        wavelength = s["Lambda"]
        flux_15deg = s["A15P0.50"]
        # ... analysis ...
    
    
    MODIFIED CODE (Option 1 - Using loader class):
    -----------------------------------------------
    from blueshifts_hdf5_loader import BlueshiftsHDF5Loader
    loader = BlueshiftsHDF5Loader("blueshifts_sed_change.h5")
    
    for filename in ["run47.spec", "run47_aniso.spec"]:
        s = loader.read_spectrum(filename)
        wavelength = s["Lambda"]
        flux_15deg = s["A15P0.50"]
        # ... analysis ... (rest of code unchanged!)
    
    
    MODIFIED CODE (Option 2 - Direct function):
    -------------------------------------------
    from blueshifts_hdf5_loader import read_hdf5_spectrum
    
    for filename in ["run47.spec", "run47_aniso.spec"]:
        s = read_hdf5_spectrum("blueshifts_sed_change.h5", filename)
        wavelength = s["Lambda"]
        flux_15deg = s["A15P0.50"]
        # ... analysis ... (rest of code unchanged!)
    """
    pass


if __name__ == "__main__":
    import sys
    
    # Demo usage
    if len(sys.argv) < 2:
        print("Usage: python blueshifts_hdf5_loader.py <hdf5_file> [filename]")
        print("\nExample:")
        print("  python blueshifts_hdf5_loader.py blueshifts_sed_change.h5")
        print("  python blueshifts_hdf5_loader.py blueshifts_sed_change.h5 run47_aniso.spec")
        sys.exit(1)
    
    hdf5_file = sys.argv[1]
    
    # Load data
    loader = BlueshiftsHDF5Loader(hdf5_file)
    
    if len(sys.argv) >= 3:
        # Load specific file
        filename = sys.argv[2]
        print(f"\nLoading: {filename}")
        s = loader.read_spectrum(filename)
        
        print(f"Columns: {s.colnames}")
        print(f"Wavelength range: {s['Lambda'][0]:.1f} - {s['Lambda'][-1]:.1f} Å")
        print(f"Number of wavelength points: {len(s['Lambda'])}")
        
        # Show first few rows
        print("\nFirst 5 rows:")
        print(s[:5])
    else:
        # List all files
        print(f"\nAvailable files in {hdf5_file}:")
        files = loader.list_files()
        for f in files:
            print(f"  {f}")
        
        print(f"\nTotal: {len(files)} files")
        
        # Show query example
        print("\nQuery examples:")
        if 'run' in loader.parameters.dtype.names:
            runs = np.unique(loader.parameters['run'])
            print(f"  Available runs: {runs}")
            
            # Query first run
            run = runs[0]
            matches = loader.query(run=run)
            print(f"  Files with run={run}: {matches}")


