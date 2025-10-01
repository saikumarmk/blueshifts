#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Figure 4: Inclination analysis using HDF5 compressed data

CHANGES FROM ORIGINAL:
- Line 18-22: Import HDF5 loader and set up paths
- Line 36-52: Added THETA_PARAMS lookup table (replaces .pf file reading!)
- Line 63-68: Initialize HDF5 loader for each alpha value
- Line 73: Use loader.list_files() to get available files
- Line 81: Use loader.read_spectrum() instead of io.read()
- Line 101-106: Get parameters from filename instead of .pf files
- Line 130-132: Fix label formatting (remove \textsc and ~ characters)
- Line 139-152: Fix label formatting throughout
- Line 164: Disable LaTeX (tex=False)

✅ NOW FULLY INDEPENDENT - No filesystem access needed!
"""

import astropy.io.ascii as io 
import numpy as np 
import matplotlib.pyplot as plt
from scipy.signal import savgol_filter
from scipy.interpolate import interp1d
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


def make_figure(alphas = ["0.5", "1", "1.5"]):

	print ("Making figure 4 (HDF5 version)...")
	cmap_names = blueshift_util.cmap_dict 
	th_label = [70, 45, 20]


	fig_cdf, ax_cdf = plt.subplots(figsize=(6,5), nrows=1, ncols=1)

	colors = ["C0", "C1", "C2"]
	for ialpha,alpha_str in enumerate(alphas):
		Alpha, AlphaString, data_dir, speclist = blueshift_util.get_filenames_for_alpha(override=alpha_str)
		print (data_dir, alpha_str)

		# Load data from HDF5
		hdf5_filename = f"blueshifts_alpha{alpha_str}.h5"
		hdf5_path = os.path.join(os.path.dirname(__file__), "..", "Data", hdf5_filename)
		loader = BlueshiftsHDF5Loader(hdf5_path)

		fig, ax = plt.subplots(figsize=(6,5), nrows=1, ncols=1)
		all_blueshifts = []
		all_angles = []

		for itb, tb in enumerate(["thmin70", "thmin45", "thmin20"]):


			# ← CHANGED: Use loader to get file list
			fnames = [f for f in loader.list_files() if ".spec" in f and tb in f and "tau" not in f]
			norm, mappable = blueshift_util.get_norm_mappable(cmap=cmap_names[tb])
			ilabel = 0

			print (tb)

			for j,f in enumerate(tqdm(fnames)):

				try:
					# ← CHANGED: Use HDF5 loader
					s = loader.read_spectrum(f)
				except Exception as e:
					print ("Error for", f, e)
					continue

				wavelength = s["Lambda"]
				velocity = (wavelength - 1550.0) / 1550.0 * const.c.cgs 
				velocity = velocity.to(u.km/u.s)

				# ← CHANGED: Get parameters from filename (no .pf file needed!)
				params = get_theta_params(f)
				theta1 = params['theta1']
				theta2 = params['theta2']
				theta_b = 0.5 * (theta1 + theta2)
				launch = params['launch']

				if launch == 50:
					edgecolor="k"
				else:
					edgecolor="None"

				angles = np.arange(5,int(theta1)+5,5)

				blueshifts = np.zeros_like(angles, dtype=float)
				ews = np.zeros_like(angles, dtype=float)

				for i in range(len(angles)):
					colname = "A{:02d}P0.50".format(angles[i])

					fcont = blueshift_util.fit_continuum(wavelength, s[colname])

					# get blueshift 
					blueshifts[i] =  blueshift_util.get_blueshift(velocity/(u.km / u.s), s[colname], fcont)
					ews[i] = blueshift_util.get_ew(wavelength, velocity/(u.km / u.s), s[colname], fcont)


				if np.all(ews > 5):
					if ilabel == 0:
						label = r"$\theta_{{\rm min}} = {:.0f}^\circ$".format(th_label[itb])
						ilabel+=1
					else:
						label = None
					ax.plot(blueshifts, angles, color=mappable.to_rgba(angles[3]), label=label)
					ax.scatter(blueshifts, angles, facecolors=mappable.to_rgba(angles), edgecolors=edgecolor, s=80, alpha=1, zorder=3)

					for i,b in enumerate(blueshifts):
						all_blueshifts.append(b)
						all_angles.append(angles[i])

		ax.legend(frameon=False)
		ax.grid(ls=":")
		# ← FIXED: Remove \textsc and ~ characters
		ax.set_xlabel(r"C ɪᴠ Blueshift (km s$^{-1}$)", fontsize=16)
		ax.set_ylabel(r"$\theta_i$ ($^\circ$)", fontsize=16)
		ax.set_xlim(-2000,3000)
		figure_dir = os.path.abspath(os.path.join(os.path.dirname(__file__ ), '..', 'Figures'))
		fig.tight_layout(pad=0.05)
		if Alpha == 0.5:
			# ← FIXED: Add bbox_inches='tight'
			blueshift_util.save_paper_figure("fig4.pdf", fig=fig, bbox_inches='tight')
		else:
			blueshift_util.save_paper_figure("fig4_{}.pdf".format(AlphaString), fig=fig, bbox_inches='tight')

		angles_crit = np.arange(0,90,5)
		count = np.zeros_like(angles_crit)
		all_angles = np.array(all_angles)
		all_blueshifts = np.array(all_blueshifts)

		for i,a in enumerate(angles_crit):
			select = (all_angles <= a)
			count[i] = np.sum(all_blueshifts[select] > 500)

		ax_cdf.plot(angles_crit, count/count[-1], "-o", lw=4, c=colors[ialpha], label=r"$\alpha = {}$".format(alpha_str))
		# ← FIXED: Remove ~ characters
		ax_cdf.set_xlabel(r"$\theta$ ($^\circ$)", fontsize=20)
		ax_cdf.set_ylabel(r"Fraction of All Blueshifts at $\theta_i<\theta$", fontsize=18)
		fig_cdf.tight_layout(pad=0.05)
		ax_cdf.grid(ls=":")
		ax_cdf.set_xlim(0,70)
		ax_cdf.set_ylim(0,1.05)

	ax_cdf.legend(frameon=False)
	blueshift_util.save_paper_figure("fig4b_hdf5.pdf", fig=fig_cdf, bbox_inches='tight')
	print ("Done.")

if __name__ == "__main__":
	# ← FIXED: Disable LaTeX
	blueshift_util.set_plot_defaults(tex=False)
	make_figure()

