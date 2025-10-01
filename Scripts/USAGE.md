# Blueshifts Scripts - Usage Guide

## Quick Start

Generate all figures with a single command:

```bash
cd blueshifts/Scripts
python3.13 generate_all_figures.py
```

This will generate 3 core figures:
- `fig5.pdf` - Impact studies
- `fig10.pdf` - Parameter variations
- `fig12.pdf` - SED plots

All outputs are saved to `../Figures/`

## Generate Individual Figures

Run any figure script individually:

```bash
python3.13 fig5_Impacts.py
python3.13 fig10_StepPar.py
python3.13 fig12_SedPlot.py
```

## Optional Figures

Some figures require additional data files (from `Scripts_original/`):

```bash
python3.13 generate_all_figures.py --all  # Includes optional figures
```

Optional figures:
- `fig4_Inclination.py` - Requires speclist.txt files
- `fig6_BlueshiftSkew.py` - Requires additional data files

## Requirements

- Python 3.11+
- Required packages (install with `pip install -r ../requirements.txt`):
  - h5py
  - astropy
  - matplotlib
  - scipy
  - numpy
  - tqdm

## File Structure

```
Scripts/
├── generate_all_figures.py      # Run all figures
├── fig5_Impacts.py              # Individual figure scripts
├── fig10_StepPar.py
├── fig12_SedPlot.py
├── blueshifts_hdf5_loader.py    # Data loader
├── blueshifts_compressor.py     # Compression tool
└── blueshift_util.py            # Utility functions
```

## Troubleshooting

**Import Error**: Make sure you're running from the `Scripts/` directory:
```bash
cd blueshifts/Scripts
python3.13 fig5_Impacts.py
```

**Missing HDF5 files**: Make sure `Data/*.h5` files exist:
```bash
ls ../Data/*.h5
```

**LaTeX errors**: Scripts use mathtext (no LaTeX required). If you see LaTeX errors, the script may have `tex=True` - change to `tex=False` in the script.

## Performance

- Figure generation: ~2-3 seconds per figure
- Total time (3 figures): ~8 seconds
- Data loading: 500-1000x faster than raw .spec files
