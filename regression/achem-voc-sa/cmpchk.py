#!/usr/bin/env python

# Compares this case's MAPL3 checkpoints with the MAPL2 states captured after
# ACHEM's run phase: ACHEM's import, internal and export states. Prints, per
# variable present in both files, the min, max and L2 norm of the difference,
# and a summary of the variables that differ. Run from the run directory after
# the run. Not used by ctest.

import numpy as np
import netCDF4 as nc4

baseline_dir = "/home/bmauer/input/achem/voc/C12L72/new-style"
# Undefined points are left out: MAPL2's (1e15) is the baseline's _FillValue, masked on read
MAPL3_UNDEF = -np.finfo(np.float32).max

differ = []
compared = 0

for state in ["import", "internal", "export"]:
    baseline = f"{baseline_dir}/ACHEM_{state}_after_runPhase1.nc"
    current = f"checkpoints/last/ACHEM_{state}.nc"
    print(f"\nACHEM {state}")
    with nc4.Dataset(baseline) as bas, nc4.Dataset(current) as cur:
        names = [v for v in bas.variables
                 if v in cur.variables and v not in bas.dimensions and v not in cur.dimensions
                 and v not in ("lons", "lats", "corner_lons", "corner_lats", "time")
                 and bas[v].ndim >= 3]
        for v in names:
            bas_var = bas[v][:]
            cur_var = np.ma.masked_equal(cur[v][0], MAPL3_UNDEF)
            diff = (bas_var - cur_var).filled(0.0)
            diffnorm = np.linalg.norm(diff)
            compared += 1
            print(f" {v:<20} diff (min, max, norm): {np.min(diff)}, {np.max(diff)}, {diffnorm}")
            if diffnorm != 0.0 or np.any(np.isnan(diff)):
                differ.append(f"{state}:{v}")

print(f"\nVariables compared: {compared}")
print("Variables that differ:", " ".join(differ) if differ else "none")
