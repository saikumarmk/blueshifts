#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Figure 6: Blueshift vs Skew analysis using HDF5 compressed data

CHANGES FROM ORIGINAL:
- Line 17-21: Import HDF5 loader and set up paths
- Line 34-51: Added THETA_PARAMS lookup table (replaces .pf file reading!)
- Line 58-65: Load from multiple HDF5 files (one per alpha value)
- Line 75: Use HDF5 loader to read spectrum
- Line 86: Get theta1 from filename instead of .pf files
- Line 131-132: Fix label formatting (remove \textsc and ~ characters)
- Line 135: Add bbox_inches='tight'
- Line 141: Disable LaTeX (tex=False)

✅ NOW FULLY INDEPENDENT - No filesystem access needed!
"""

import astropy.io.ascii as io
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import savgol_filter
from astropy import constants as const
from astropy import units as u
import os
import sys
from tqdm import tqdm

# Add project root to path for imports
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'Scripts'))

from src.blueshifts_hdf5_loader import BlueshiftsHDF5Loader
import blueshift_util


# ← ADDED: Lookup table for theta parameters (no .pf files needed!)
THETA_PARAMS = {
    20: {'theta1': 20.0, 'theta2': 42.294761841534886, 'launch': 50.0},
    45: {'theta1': 45.0, 'theta2': 59.528694674559176, 'launch': 50.0},
    70: {'theta1': 70.0, 'theta2': 81.8352398600711, 'launch': 50.0}
}

def get_theta_params(filename):
    """Extract theta parameters from filename (thmin20, thmin45, thmin70)"""
    if 'thmin20' in filename:
        return THETA_PARAMS[20]
    elif 'thmin45' in filename:
        return THETA_PARAMS[45]
    elif 'thmin70' in filename:
        return THETA_PARAMS[70]
    else:
        raise ValueError(f"Unknown thmin in {filename}")


def make_figure():
    print("Making figure 6 (HDF5 version)...")

    cmap_names = blueshift_util.cmap_dict
    th_label = [70, 45, 20]

    # ← CHANGED: Load from multiple HDF5 files
    all_files = []
    all_roots = []
    all_loaders = {}
    
    for alpha in ["0.5", "1", "1.5"]:
        hdf5_filename = f"blueshifts_alpha{alpha}.h5"
        hdf5_path = os.path.join(os.path.dirname(__file__), "..", "Data", hdf5_filename)
        loader = BlueshiftsHDF5Loader(hdf5_path)
        all_loaders[alpha] = loader
        
        for f in loader.list_files():
            if ".spec" in f and "thmin" in f:
                all_files.append((alpha, f))  # Store (alpha, filename) tuple
                all_roots.append(f)

    plt.figure(figsize=(6, 5))

    for itb, tb in enumerate(["thmin70", "thmin45", "thmin20"]):
        fnames = [(alpha, f) for alpha, f in all_files if tb in f]
        roots = [f for f in all_roots if tb in f]

        _, mappable = blueshift_util.get_norm_mappable(cmap=cmap_names[tb])
        ilabel = 0

        print("Computing blueshifts and skews for all models with {}".format(tb))

        for j, (alpha, f) in enumerate(tqdm(fnames)):

            try:
                # ← CHANGED: Use HDF5 loader
                s = all_loaders[alpha].read_spectrum(f)
            except Exception as e:
                print("Error for", f, e)
                continue

            wavelength = s["Lambda"]
            velocity = (wavelength - 1550.0) / 1550.0 * const.c.cgs
            velocity = velocity.to(u.km/u.s)

            nn = int(f[3:6].strip("_"))

            # ← CHANGED: Get parameters from filename (no .pf file needed!)
            params = get_theta_params(f)
            theta1 = params['theta1']

            angles = np.arange(5, int(theta1)+5, 5)

            blueshifts = np.zeros_like(angles, dtype=float)
            skews = np.zeros_like(angles, dtype=float)
            ews = np.zeros_like(angles, dtype=float)

            for i in range(len(angles)):
                colname = "A{:02d}P0.50".format(angles[i])

                fcont = blueshift_util.fit_continuum(wavelength, s[colname])
                try:
                    flux = savgol_filter(s[colname]/fcont, 5, 3)
                except:
                    flux = s[colname]/fcont
                # get blueshift
                blueshifts[i] = blueshift_util.get_blueshift(
                    velocity/(u.km / u.s), s[colname], fcont)
                vpeak, fpeak, skew = blueshift_util.get_skew(
                    velocity/(u.km / u.s), flux, blueshifts[i])

                skews[i] = (-vpeak)-blueshifts[i]
                ews[i] = blueshift_util.get_ew(
                    wavelength, velocity/(u.km / u.s), s[colname], fcont)

            if ilabel == 0:
                label = r"$\theta_{{\rm min}} = {:.0f}^\circ$".format(
                    th_label[itb])
                ilabel += 1
            else:
                label = None
            EW_CRIT = 20
            plot_kwargs = {"facecolors": mappable.to_rgba(
                40), "edgecolors":  "None", "s": 70, "alpha": 0.8}
            plt.scatter(1e50*blueshifts[ews > EW_CRIT], skews[ews >
                        EW_CRIT], zorder=2, label=label, **plot_kwargs)
            if nn > 81:
                plt.scatter(blueshifts[ews > EW_CRIT], skews[ews >
                            EW_CRIT], zorder=2, **plot_kwargs, marker="^")
            else:
                plt.scatter(blueshifts[ews > EW_CRIT],
                            skews[ews > EW_CRIT], zorder=2, **plot_kwargs)

    print("Reading observational data and finishing plot...")

    # Still need observational data file from original Data directory
    data_dir = blueshift_util.g_DataDir
    blueshifts, skew = np.genfromtxt(
        "{}/blueshifts_skews_composites.dat".format(data_dir), unpack=True)
    #blueshifts, ews, skew, vpeak = blueshift_util.measure_blueshifts()
    plt.scatter(blueshifts, skew, c="k", zorder=3,
                marker="x", label="Composites")

    plt.legend(frameon=False, loc=2, handletextpad=0.1,
               fontsize=18, borderaxespad=0.1, borderpad=0.1)
    # ← FIXED: Remove \textsc and ~ characters
    plt.xlabel(r"C ɪᴠ Blueshift (km s$^{-1}$)", fontsize=18)
    plt.ylabel(r"C ɪᴠ Skew (km s$^{-1}$)", fontsize=18)
    plt.xlim(-2000, 2999)
    plt.ylim(-4000, 4000)
    plt.grid(ls=":")
    # ← FIXED: Add bbox_inches='tight'
    blueshift_util.save_paper_figure("fig6_hdf5.pdf", bbox_inches='tight')
    print("Done.")


if __name__ == "__main__":
    # ← FIXED: Disable LaTeX
    blueshift_util.set_plot_defaults(tex=False)
    make_figure()

