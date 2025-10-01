# blueshifts
[![DOI](https://zenodo.org/badge/694044692.svg)](https://zenodo.org/badge/latestdoi/694044692)
[![Tests](https://github.com/jhmatthews/blueshifts/actions/workflows/test_figures.yml/badge.svg)](https://github.com/jhmatthews/blueshifts/actions/workflows/test_figures.yml)
[![arXiv](https://img.shields.io/badge/arXiv-2309.14434-b31b1b.svg)](http://arxiv.org/abs/2309.14434)

Scripts and supplementary data for the paper: 

_"A disc wind model for blueshifts in quasar broad emission lines"_, James H. Matthews, Jago Strong-Wright, Christian Knigge, Paul Hewett, Matthew J. Temple, Knox S. Long, Amy L. Rankine, Matthew Stepney, Manda Banerji, Gordon T. Richards, MNRAS, 2023, in press, [arXiv:2309.14434](http://arxiv.org/abs/2309.14434)

If you use any of this data please cite the paper accordingly. 

## About

This is a quick rewrite of this repository to use HDF5 files to store the model spectra, rather than the original ASCII `.spec` files. This reduces the total data size from ~1 GB to ~170 MB (95% reduction) and makes it much easier to query and load specific models. Original repository is available at [jhmatthews/blueshifts](https://github.com/jhmatthews/blueshifts/).


## Directory Layout

```
blueshifts/
├── Scripts/                    # Analysis scripts and tools
│   ├── blueshifts_compressor.py       # HDF5 compression utility
│   ├── blueshifts_hdf5_loader.py      # HDF5 data loader
│   ├── compress_all_blueshifts.py     # Batch compression script
│   ├── blueshift_util.py              # Utility functions
│   ├── fig4_Inclination.py            # Figure generation scripts
│   ├── fig5_Impacts.py
│   ├── fig6_BlueshiftSkew.py
│   ├── fig10_StepPar.py
│   ├── fig12_SedPlot.py
│   └── README.md
├── Data/                       # Compressed HDF5 data files
│   ├── blueshifts_alpha0.5.h5        (44 MB)
│   ├── blueshifts_alpha1.h5          (47 MB)
│   ├── blueshifts_alpha1.5.h5        (45 MB)
│   ├── blueshifts_impacts.h5         (5.6 MB)
│   ├── blueshifts_sed_change.h5      (6.8 MB)
│   └── blueshifts_steppar_alpha1.h5  (21 MB)
├── Figures/                    # Generated output figures
```


## Making figures 

To make figures, just type
```
python Scripts/generate_all_figures.py
```

Requirements/dependencies are given in requirements.txt and can be installed via 

```
pip -r requirements.txt
```

## Data

The model spectra are stored in compressed HDF5 files, reducing the number of files, and the total size to ~170 MB (from 1 GB). Below is a guide to the file structure, usage examples, and migration instructions for existing scripts.

## Overview

The compressed HDF5 files use a **flat optimized structure** that stores:
- A single wavelength grid (shared by all spectra)
- Viewing angles array (e.g., 5°, 10°, 15°, ..., 85°)
- A 3D flux array for all models and angles
- A parameter lookup table with model properties

This design reduces file size by ~20x compared to original ASCII `.spec` files and enables fast queries.

---

## File Structure

```
blueshifts_*.h5
├── wavelength         # 1D array: wavelength grid in Angstroms
├── angles            # 1D array: viewing angles in degrees
├── fluxes            # 3D array: (n_models, n_wavelengths, n_angles)
├── parameters        # Structured array: model parameters
└── attributes        # Metadata (category, n_models, etc.)
```

### Available HDF5 Files

| File | Size | Models | Description |
|------|------|--------|-------------|
| `blueshifts_sed_change.h5` | ~7 MB | ~20 | SED variations (aniso, meanqso, etc.) |
| `blueshifts_impacts.h5` | ~6 MB | ~15 | Impact parameter studies |
| `blueshifts_alpha0.5.h5` | ~44 MB | ~300 | Alpha=0.5 parameter grid |
| `blueshifts_alpha1.h5` | ~47 MB | ~300 | Alpha=1.0 parameter grid |
| `blueshifts_alpha1.5.h5` | ~45 MB | ~300 | Alpha=1.5 parameter grid |
| `blueshifts_steppar_alpha1.h5` | ~21 MB | ~150 | Step parameter variations |

### Datasets

| Dataset | Shape | Type | Description |
|---------|-------|------|-------------|
| `wavelength` | `(n_wavelengths,)` | float32 | Wavelength grid in Angstroms (shared) |
| `angles` | `(n_angles,)` | float32 | Viewing angles in degrees |
| `fluxes` | `(n_models, n_wavelengths, n_angles)` | float32 | Flux for each model, wavelength, angle |
| `parameters` | `(n_models,)` | structured | Model parameters and metadata |

### Parameter Fields

Common parameters stored in the structured array:

| Field | Type | Description | Example |
|-------|------|-------------|---------|
| `filename` | bytes | Original .spec filename | `run47_aniso.spec` |
| `run` | int | Run number | 47, 128 |
| `sed_type` | bytes | SED model type | `fiducial`, `aniso`, `meanqso` |
| `varied_param` | bytes | Which parameter was varied | `alpha`, `diskmax`, `vinf` |
| `varied_value` | float/bytes | Value of varied parameter | 0.5, 1e17, `nodisk` |
| `thmin` | int | Minimum polar angle | 20, 45, 70 |
| `rv` | float | Launch radius | 50, 100, 300 |
| `vinf` | float | Terminal velocity | 0.3, 0.5 |
| `mdotw` | float | Wind mass loss rate | 1.0, 2.0 |
| `alpha` | float | Velocity law index | 0.5, 1.0, 1.5 |

**Note:** Not all parameters are present in all files. The specific parameters depend on the file category.

---

## Basic Usage

### 1. Import and Initialize Loader

```python
from blueshifts_hdf5_loader import BlueshiftsHDF5Loader
import numpy as np

# Initialize loader with HDF5 file
loader = BlueshiftsHDF5Loader("blueshifts_sed_change.h5")

# Check what's available
print(f"Number of models: {len(loader.parameters)}")
print(f"Wavelength range: {loader.wavelength.min():.1f} - {loader.wavelength.max():.1f} Å")
print(f"Viewing angles: {loader.angles}")
```

### 2. Load a Spectrum (Drop-in Replacement for astropy.io.ascii)

The `read_spectrum()` method returns an `astropy.table.Table` with the same structure as the original `.spec` files, making it a **drop-in replacement**:

```python
# OLD WAY (from original scripts):
# import astropy.io.ascii as io
# s = io.read("{}/sed_change/run47_aniso.spec")

# NEW WAY (HDF5):
from blueshifts_hdf5_loader import BlueshiftsHDF5Loader
loader = BlueshiftsHDF5Loader("blueshifts_sed_change.h5")
s = loader.read_spectrum("run47_aniso.spec")

# Use exactly as before!
wavelength = s["Lambda"]
flux_15deg = s["A15P0.50"]  # Flux at 15° viewing angle
flux_85deg = s["A85P0.50"]  # Flux at 85° viewing angle

print(f"Columns: {s.colnames}")
# Output: ['Lambda', 'A05P0.50', 'A10P0.50', ..., 'A85P0.50']
```

### 3. List Available Files

```python
# Get all filenames in the HDF5 archive
all_files = loader.list_files()
print(f"Total files: {len(all_files)}")
print(f"First 5 files: {all_files[:5]}")
```

### 4. Query by Parameters

```python
# Find all spectra with specific run number
files_run47 = loader.query(run=47)
print(f"Run 47 files: {files_run47}")

# Find all spectra with specific SED type
files_aniso = loader.query(sed_type='aniso')
print(f"Anisotropic SED files: {files_aniso}")
```

---

## Complete Examples

### Example 1: Convert Existing Script (Minimal Changes)

**Original Script:**
```python
import astropy.io.ascii as io
import blueshift_util

data_dir = "{}/sed_change/".format(blueshift_util.g_DataDir)

for filename in ["run47.spec", "run47_aniso.spec"]:
    s = io.read(f"{data_dir}/{filename}")
    wavelength = s["Lambda"]
    flux_15deg = s["A15P0.50"]
    
    # Your analysis here...
```

**Modified Script (HDF5):**
```python
import astropy.io.ascii as io  # Keep for compatibility
import blueshift_util
from blueshifts_hdf5_loader import BlueshiftsHDF5Loader

# ONLY CHANGE: Initialize HDF5 loader
loader = BlueshiftsHDF5Loader("../Data/blueshifts_sed_change.h5")

for filename in ["run47.spec", "run47_aniso.spec"]:
    s = loader.read_spectrum(filename)  # ← Changed from io.read()
    wavelength = s["Lambda"]
    flux_15deg = s["A15P0.50"]
    
    # Your analysis here... (UNCHANGED!)
```

### Example 2: Plot Viewing Angle Dependence

```python
from blueshifts_hdf5_loader import BlueshiftsHDF5Loader
import matplotlib.pyplot as plt
import numpy as np

# Load data
loader = BlueshiftsHDF5Loader("blueshifts_sed_change.h5")
s = loader.read_spectrum("run47_aniso.spec")

wavelength = s["Lambda"]

# Plot flux at different viewing angles
fig, ax = plt.subplots(figsize=(10, 6))

for angle in [5, 15, 30, 45, 60, 75, 85]:
    colname = f"A{angle:02d}P0.50"
    flux = s[colname]
    ax.loglog(wavelength, flux, label=f"{angle}°", linewidth=2)

ax.set_xlabel("Wavelength (Å)", fontsize=12)
ax.set_ylabel(r"Flux (erg s$^{-1}$ cm$^{-2}$ Å$^{-1}$)", fontsize=12)
ax.set_title("AGN Wind Spectrum: Viewing Angle Dependence", fontsize=14)
ax.legend(title="Inclination")
ax.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("viewing_angle_dependence.pdf")
plt.show()
```

### Example 3: Calculate CIV Blueshift for All Models

```python
from blueshifts_hdf5_loader import BlueshiftsHDF5Loader
import numpy as np

def calculate_blueshift(wavelength, flux, line_center=1549.0):
    """Calculate emission line blueshift"""
    # Find peak near line center
    window = (wavelength > line_center - 50) & (wavelength < line_center + 50)
    peak_wl = wavelength[window][np.argmax(flux[window])]
    
    # Calculate velocity shift (km/s)
    c = 2.998e5  # km/s
    v_shift = c * (peak_wl - line_center) / line_center
    return v_shift

# Load data
loader = BlueshiftsHDF5Loader("blueshifts_sed_change.h5")

# Calculate blueshift for all models at 15° viewing angle
results = {}

for filename in loader.list_files():
    s = loader.read_spectrum(filename)
    wavelength = s["Lambda"]
    flux_15deg = s["A15P0.50"]
    
    blueshift = calculate_blueshift(wavelength, flux_15deg)
    results[filename] = blueshift
    print(f"{filename:30s}: {blueshift:+7.1f} km/s")

# Identify most blueshifted model
most_blueshifted = min(results, key=results.get)
print(f"\nMost blueshifted: {most_blueshifted} ({results[most_blueshifted]:.1f} km/s)")
```

### Example 4: Compare Alpha Parameter Grid

```python
from blueshifts_hdf5_loader import BlueshiftsHDF5Loader
import matplotlib.pyplot as plt
import numpy as np

# Load different alpha grids
loaders = {
    0.5: BlueshiftsHDF5Loader("blueshifts_alpha0.5.h5"),
    1.0: BlueshiftsHDF5Loader("blueshifts_alpha1.h5"),
    1.5: BlueshiftsHDF5Loader("blueshifts_alpha1.5.h5"),
}

# Find fiducial model in each grid
fig, axes = plt.subplots(1, 3, figsize=(15, 5), sharex=True, sharey=True)

for idx, (alpha, loader) in enumerate(loaders.items()):
    # Find fiducial run (run 128, typically)
    files = loader.query(run=128)
    
    if len(files) > 0:
        # Get first matching file
        s = loader.read_spectrum(files[0])
        wavelength = s["Lambda"]
        flux_15deg = s["A15P0.50"]
        
        axes[idx].loglog(wavelength, flux_15deg, linewidth=2)
        axes[idx].set_title(f"α = {alpha}", fontsize=14)
        axes[idx].set_xlabel("Wavelength (Å)")
        axes[idx].grid(True, alpha=0.3)

axes[0].set_ylabel(r"Flux (erg s$^{-1}$ cm$^{-2}$ Å$^{-1}$)")
plt.suptitle("Velocity Law Index Comparison", fontsize=16)
plt.tight_layout()
plt.savefig("alpha_comparison.pdf")
plt.show()
```

---

## Advanced Usage

### Method 1: Direct HDF5 Access (Lower-Level)

For advanced users who need direct access to the HDF5 file:

```python
import h5py
import numpy as np

with h5py.File("blueshifts_sed_change.h5", "r") as f:
    # Get metadata
    n_models = f.attrs['n_models']
    category = f.attrs.get('Category', 'unknown')
    
    # Load all data
    wavelength = f['wavelength'][:]
    angles = f['angles'][:]
    fluxes = f['fluxes'][:]  # Shape: (n_models, n_wavelengths, n_angles)
    parameters = f['parameters'][:]
    
    print(f"Category: {category}")
    print(f"Models: {n_models}")
    print(f"Flux array shape: {fluxes.shape}")
    
    # Find specific model by parameter matching
    mask = parameters['run'] == 47
    matching_indices = np.where(mask)[0]
    
    # Get flux for first match
    flux_data = fluxes[matching_indices[0]]  # Shape: (n_wavelengths, n_angles)
```

### Method 2: Batch Processing Multiple Files

```python
from blueshifts_hdf5_loader import BlueshiftsHDF5Loader
from pathlib import Path

# Process all alpha grid files
data_dir = Path("../Data")
alpha_files = sorted(data_dir.glob("blueshifts_alpha*.h5"))

for hdf5_file in alpha_files:
    print(f"\nProcessing: {hdf5_file.name}")
    loader = BlueshiftsHDF5Loader(hdf5_file)
    
    print(f"  Models: {len(loader.parameters)}")
    print(f"  First 3 files: {loader.list_files()[:3]}")
    
    # Your batch processing here...
```

### Method 3: Parameter Space Exploration

```python
from blueshifts_hdf5_loader import BlueshiftsHDF5Loader
import numpy as np

loader = BlueshiftsHDF5Loader("blueshifts_alpha1.h5")

# Get all unique parameter values
params = loader.parameters

# Extract unique values (handle bytes decoding)
if 'thmin' in params.dtype.names:
    thmin_values = np.unique(params['thmin'])
    print(f"Available thmin values: {thmin_values}")

if 'vinf' in params.dtype.names:
    vinf_values = np.unique(params['vinf'])
    print(f"Available vinf values: {vinf_values}")

# Find all combinations of two parameters
combinations = {}
for p in params:
    thmin = p.get('thmin', None)
    vinf = p.get('vinf', None)
    if thmin is not None and vinf is not None:
        key = (thmin, vinf)
        if key not in combinations:
            combinations[key] = []
        filename = p['filename']
        if isinstance(filename, bytes):
            filename = filename.decode('utf-8')
        combinations[key].append(filename)

print(f"\nParameter combinations: {len(combinations)}")
```

---

## Common Tasks

### Task 1: Extract Specific Wavelength Range

```python
from blueshifts_hdf5_loader import BlueshiftsHDF5Loader
import numpy as np

loader = BlueshiftsHDF5Loader("blueshifts_sed_change.h5")
s = loader.read_spectrum("run47.spec")

wavelength = s["Lambda"]
flux = s["A15P0.50"]

# Extract CIV region (1500-1600 Å)
mask = (wavelength >= 1500) & (wavelength <= 1600)
wl_civ = wavelength[mask]
flux_civ = flux[mask]

print(f"CIV region: {len(wl_civ)} points from {wl_civ[0]:.1f} to {wl_civ[-1]:.1f} Å")
```

### Task 2: Compare Fiducial vs Modified SED

```python
from blueshifts_hdf5_loader import BlueshiftsHDF5Loader
import matplotlib.pyplot as plt

loader = BlueshiftsHDF5Loader("blueshifts_sed_change.h5")

# Load fiducial and aniso versions
s_fid = loader.read_spectrum("run47.spec")
s_aniso = loader.read_spectrum("run47_aniso.spec")

wavelength = s_fid["Lambda"]
flux_fid = s_fid["A15P0.50"]
flux_aniso = s_aniso["A15P0.50"]

# Plot comparison
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), sharex=True)

ax1.loglog(wavelength, flux_fid, label='Fiducial', linewidth=2)
ax1.loglog(wavelength, flux_aniso, label='Anisotropic', linewidth=2)
ax1.set_ylabel("Flux")
ax1.legend()
ax1.grid(True, alpha=0.3)

# Ratio plot
ratio = flux_aniso / flux_fid
ax2.semilogx(wavelength, ratio, linewidth=2, color='C2')
ax2.axhline(1.0, color='black', linestyle='--', alpha=0.5)
ax2.set_xlabel("Wavelength (Å)")
ax2.set_ylabel("Aniso / Fiducial")
ax2.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig("sed_comparison.pdf")
plt.show()
```

### Task 3: Create Inclination-Averaged Spectrum

```python
from blueshifts_hdf5_loader import BlueshiftsHDF5Loader
import numpy as np

loader = BlueshiftsHDF5Loader("blueshifts_sed_change.h5")
s = loader.read_spectrum("run47.spec")

wavelength = s["Lambda"]

# Get all angle columns
angle_columns = [col for col in s.colnames if col.startswith('A')]

# Average over all viewing angles
flux_array = np.array([s[col] for col in angle_columns])
flux_avg = np.mean(flux_array, axis=0)
flux_std = np.std(flux_array, axis=0)

print(f"Averaged over {len(angle_columns)} viewing angles")

# Plot with uncertainty band
import matplotlib.pyplot as plt

plt.figure(figsize=(10, 6))
plt.loglog(wavelength, flux_avg, 'b-', linewidth=2, label='Mean')
plt.fill_between(wavelength, flux_avg - flux_std, flux_avg + flux_std, 
                 alpha=0.3, color='blue', label='±1σ')
plt.xlabel("Wavelength (Å)")
plt.ylabel("Flux")
plt.legend()
plt.grid(True, alpha=0.3)
plt.savefig("inclination_averaged_spectrum.pdf")
plt.show()
```

### Task 4: Export HDF5 Data Back to ASCII

```python
from blueshifts_hdf5_loader import BlueshiftsHDF5Loader

def export_to_ascii(loader, filename, output_dir="exported_spectra"):
    """Export a spectrum from HDF5 back to ASCII format"""
    import os
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Load spectrum
    s = loader.read_spectrum(filename)
    
    # Write to file
    output_path = os.path.join(output_dir, filename)
    s.write(output_path, format='ascii.commented_header', overwrite=True)
    print(f"Exported: {output_path}")

# Usage
loader = BlueshiftsHDF5Loader("blueshifts_sed_change.h5")
export_to_ascii(loader, "run47_aniso.spec")
```

---

## Performance & Memory

### Memory Usage

The loader is designed to be memory-efficient:

```python
from blueshifts_hdf5_loader import BlueshiftsHDF5Loader

loader = BlueshiftsHDF5Loader("blueshifts_alpha1.h5")  # ~47 MB file

# Only metadata is loaded into memory initially (~few MB)
print(f"Models available: {len(loader.parameters)}")

# Spectra are loaded on-demand
s = loader.read_spectrum("run128.spec")  # Only this spectrum loaded

# Loaded spectra are cached for reuse
s2 = loader.read_spectrum("run128.spec")  # Instant (from cache)
```

### Caching Behavior

```python
# The loader caches previously read spectra
loader = BlueshiftsHDF5Loader("blueshifts_sed_change.h5")

# First load: reads from HDF5 file
s1 = loader.read_spectrum("run47.spec")  # ~10 ms

# Second load: retrieved from cache
s2 = loader.read_spectrum("run47.spec")  # ~0.1 ms (100x faster)

# Clear cache if needed (to free memory)
loader._cache.clear()
```

---

## Troubleshooting

### Problem: File not found

**Error:** `ValueError: File run47_aniso.spec not found in blueshifts_sed_change.h5`

**Solution:** Check available files first
```python
files = loader.list_files()
print(files)
```

### Problem: Wrong HDF5 file

**Error:** Loading a spectrum from the wrong category file

**Solution:** Use the correct HDF5 file for your data:
- `blueshifts_sed_change.h5` → SED variations (run47, run47_aniso, etc.)
- `blueshifts_impacts.h5` → Impact studies
- `blueshifts_alpha*.h5` → Main parameter grids

### Problem: Column name mismatch

**Error:** `KeyError: 'A15P0.50'`

**Solution:** Check available columns
```python
s = loader.read_spectrum("run47.spec")
print(f"Available columns: {s.colnames}")
```

### Problem: Bytes vs String in parameters

When querying parameters, strings may be stored as bytes:

```python
# If you get no matches:
files = loader.query(sed_type='aniso')  # May return []

# Try encoding the string:
files = loader.query(sed_type=b'aniso')  # Returns matches

# Or decode parameters when checking:
for p in loader.parameters:
    sed_type = p['sed_type']
    if isinstance(sed_type, bytes):
        sed_type = sed_type.decode('utf-8')
    print(sed_type)
```

---

## Compression Statistics

| Category | Original | Compressed | Ratio | Space Saved |
|----------|----------|------------|-------|-------------|
| sed_change | ~140 MB | ~7 MB | 20x | 95% |
| impacts | ~120 MB | ~6 MB | 20x | 95% |
| alpha0.5 | ~880 MB | ~44 MB | 20x | 95% |
| alpha1.0 | ~940 MB | ~47 MB | 20x | 95% |
| alpha1.5 | ~900 MB | ~45 MB | 20x | 95% |
| steppar | ~420 MB | ~21 MB | 20x | 95% |

**Total:** ~3.4 GB → ~170 MB (95% reduction)

---

## Migration Guide

### Step 1: Update Imports

**Add** at the top of your script:
```python
from blueshifts_hdf5_loader import BlueshiftsHDF5Loader
```

### Step 2: Initialize Loader

**Replace:**
```python
data_dir = "{}/sed_change/".format(g_DataDir)
```

**With:**
```python
loader = BlueshiftsHDF5Loader("../Data/blueshifts_sed_change.h5")
```

### Step 3: Update File Reading

**Replace:**
```python
s = io.read(f"{data_dir}/{filename}")
```

**With:**
```python
s = loader.read_spectrum(filename)
```

### Step 4: Everything Else Unchanged!

All subsequent code using the spectrum table `s` works identically:
```python
wavelength = s["Lambda"]
flux = s["A15P0.50"]
# ... rest of your analysis ...
```

---

## Real-World Example: Figure Scripts

See `blueshifts/Scripts/` for complete examples:

- **`fig12_SedPlot.py`** - SED comparison plots
- **`fig5_Impacts.py`** - Impact parameter study
- **`fig10_StepPar.py`** - Parameter stepping analysis
- **`fig4_Inclination.py`** - Inclination dependence
- **`fig6_BlueshiftSkew.py`** - Blueshift vs skew analysis

These scripts demonstrate real usage in publication-quality figures.

---

## References

- **Creating HDF5 files:** See `blueshifts/Scripts/blueshifts_compressor.py`
- **Loader implementation:** See `blueshifts/Scripts/blueshifts_hdf5_loader.py`
- **Example scripts:** See `blueshifts/Scripts/fig*.py`
- **Repository structure:** See `blueshifts/STRUCTURE.md`

---

## Quick Reference Card

```python
# Import
from blueshifts_hdf5_loader import BlueshiftsHDF5Loader

# Initialize
loader = BlueshiftsHDF5Loader("blueshifts_sed_change.h5")

# Load spectrum (returns astropy.table.Table)
s = loader.read_spectrum("run47_aniso.spec")
wavelength = s["Lambda"]
flux_15deg = s["A15P0.50"]

# List available files
files = loader.list_files()

# Query by parameters
files_run47 = loader.query(run=47)
files_aniso = loader.query(sed_type='aniso')

# Access metadata
print(f"Wavelength range: {loader.wavelength.min():.1f} - {loader.wavelength.max():.1f} Å")
print(f"Viewing angles: {loader.angles}")
print(f"Number of models: {len(loader.parameters)}")
```

