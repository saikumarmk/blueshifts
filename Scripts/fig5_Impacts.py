#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Figure 5: Impacts analysis using HDF5 compressed data

CHANGES FROM ORIGINAL:
- Line 12-16: Import HDF5 loader and set up paths
- Line 45: Use loader.read_spectrum() instead of io.read()
- Line 89-90: Fix label formatting (remove ~ characters)
- Line 93: Use bbox_inches='tight'
- Line 98: Disable LaTeX (tex=False)
"""

import matplotlib.pyplot as plt
from astropy import units as u
import os
import sys
from scipy.signal import savgol_filter
from astropy import constants as const
import matplotlib.patheffects as pe
import astropy.io.ascii as io

# Add project root to path for imports
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'Scripts'))

from src.blueshifts_hdf5_loader import BlueshiftsHDF5Loader
import blueshift_util


def make_figure():
    """Make figure 5 from the blueshifts paper (HDF5 version)
    """
    print("Making figure 5...", end="")
    W0 = 1450

    # Load data from HDF5
    hdf5_path = os.path.join(os.path.dirname(__file__), "..", "Data", "blueshifts_impacts.h5")
    loader = BlueshiftsHDF5Loader(hdf5_path)

    runs = ["run47", "run128"]

    suffixes = [["", "_restart_norot", "_restart_nolineopacity"],
                ["_diskmax_3e16", "_restart_nolineopacity_nodisk"]]
    suffixes = [["", "_restart_norot", "_restart_nolineopacity"], ]

    labels = [[["Model e)", "No rotation", "No line RT"], ],
              [["Model n)", "No rotation", "No line RT"], ]]
    blueshift_util.set_cmap_cycler("Spectral_r", 5)
    colors = ["C2", "C0", "C4"]

    fig, axes = plt.subplots(figsize=(6, 4), nrows=1, ncols=2)

    for irun, run in enumerate(runs):
        for i, suffix in enumerate(suffixes):
            # plt.subplot(2,2,i+1)
            iplot = irun + (i * 2)
            ax = axes[irun]

            for i_s, s in enumerate(suffix):
                # Construct filename
                filename = run + s + ".spec"
                
                # ← CHANGED: Use HDF5 loader
                s1 = loader.read_spectrum(filename)

                angle = "A15P0.50"

                plot_label = labels[irun][i][i_s]

                fl = s1["{}".format(angle)]
                w = s1["Lambda"]
                w = w[::-1]
                fl = fl[::-1]
                cc = blueshift_util.fit_continuum(
                    w, fl, window_length=15, polyorder=7)
                fl = savgol_filter(fl/cc, 15, 3)

                if i_s == 0:
                    path = [
                        pe.Stroke(linewidth=6, foreground='#7f7f7f'), pe.Normal()]
                else:
                    path = None

                velocity = (w - 1550.0) / 1550.0 * const.c.cgs
                velocity = velocity.to(u.km/u.s)

                ax.plot(velocity/1e3, fl, alpha=1, zorder=5,
                        label=plot_label, lw=3, path_effects=path, c=colors[i_s])
                ax.set_xlim(-8, 8)

            ax.set_ylim(0.8, 6)
            ax.axvline(0, ls="--", alpha=1, c="k")

            if irun == 0:
                # ← FIXED: Remove ~ characters
                ax.set_ylabel(r"Normalised $F_\lambda$")
            else:
                ax.set_yticklabels([])
            # ← FIXED: Proper mathtext formatting
            ax.set_xlabel(r"Velocity ($10^3$ km s$^{-1}$)")

    figure_dir = os.path.abspath(os.path.join(
        os.path.dirname(__file__), '..', 'Figures'))
    plt.tight_layout(pad=0.05)
    # ← FIXED: Add bbox_inches='tight'
    plt.savefig("{}/fig5_hdf5.pdf".format(figure_dir), dpi=300, bbox_inches='tight')
    print("Done.")


if __name__ == "__main__":
    # ← FIXED: Disable LaTeX
    blueshift_util.set_plot_defaults(tex=False)
    make_figure()

