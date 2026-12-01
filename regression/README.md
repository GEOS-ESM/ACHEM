# ACHEM MAPL3 regression test

The case runs ACHEM's run phase for one 450 s step, starting from state
captured in a MAPL2 GEOSgcm run, and compares the MAPL3 checkpoints with a
stored baseline. Porting history: `../mapl3-porting-notes.md`.

| Case | Configuration | Status |
|---|---|---|
| `achem-voc-sa` | shipped `ACHEM_GridComp.rc`: VOC chemistry only (gas, aqueous, OCS off) | matches the MAPL2 capture (2026-11-30); data not yet published |

## Running

`CMakeLists.txt` registers one ctest per line of `cases.txt`, label
`REGRESSION`:

```
ctest -R achem
```

Every case depends on the `achem/sync_data` fixture, which syncs
`s3://gmao-usw2-si-team/regression-data/GEOSagcm_GridComp/GEOSphysics_GridComp/GEOSchem_GridComp/ACHEM`
into `$LOCAL_REGRESSION_DATA_DIR/<same path>` (`LOCAL_REGRESSION_DATA_DIR` is
read when CMake configures; re-run CMake after changing it). If the case's data
directory is missing, the test prints "Regression data not found ... skipping"
and passes without running.

`run_case.cmake` copies the case directory and the restarts in
`<data>/achem-voc-sa/checkpoints/2000-04-14T22:00:00/` into a scratch
directory, runs `GEOS.x mapl.yaml` on 6 processes, and, on IntelLLVM (ifx)
builds only, compares every file in `<data>/achem-voc-sa/checkpoints/last/`
with `nccmp` (NaNs equal; `lons`, `lats`, `corner_lons`, `corner_lats`
ignored).

## `achem-voc-sa`

```
Root                     (configurable_gridcomp; C12, 72 levels)
├── DataForACHEM         (configurable_gridcomp)
└── ACHEM                (libACHEM.so, phase "run")
```

- **Clock:** `cap_restart.yaml` starts at `2000-04-14T22:00:00`; `dt` and
  `segment_duration` are `PT450S` (the MAPL2 run's `HEARTBEAT_DT` and
  `ACHEM_DT`), so one step runs. The time step enters the VOC emissions, the
  OH diurnal cycle and the SOA production rates.
- **Configuration:** `achem.yaml`: the keys of `../ACHEM_GridComp.yaml`, which
  are those of the MAPL2 run's `ACHEM_GridComp.rc`.
- **Imports:** `DataForACHEM`'s internal state holds ACHEM's 8 imports with
  VOC chemistry alone (`AIRDENS`, `DELP`, `PLE`, `T`, `OH`, `CO_BIOMASS_VOC`,
  `CO_BF_VOC`, `CO_FS_VOC`), re-exports them, and `root.yaml` connects them to
  ACHEM.
- **Exports:** `history.yaml` (a collection that never writes) activates the
  exports the MAPL2 run had allocated: `pSOA_ANTHRO_VOC`, `pSOA_BIOB_VOC`.
  `VOC` and `VOCbiob` are internals re-exported (always active). `OH` and the
  `pSOA_*_VOC_MMRday` exports are not activated, so not compared.
- **Restarts:** `DataForACHEM_internal.nc` and `ACHEM_internal.nc`.
- **Baseline:** `ACHEM_{import,internal,export}.nc`, from a MAPL3 ifx Debug run
  that matched the MAPL2 capture (below).
- **Services:** ACHEM subscribes `VOC` and `VOCbiob` to `TRADV`, `TRDIFF` and
  `MTR`; no provider is in the case, and unconnected subscriptions are
  accepted.

## Creating the data from a MAPL2 capture

The capture comes from a MAPL2 GEOSgcm (`develop`, MAPL `v2.74.0`, the ACHEM
commit the port started from; ifx 2025.3 Debug) at C12L72, with
`COMPONENT_TO_RECORD: ACHEM` in `AGCM.rc` (start 21:00, 450 s steps, capture
at 22:00). It writes `ACHEM_{import,internal,export}_{before,after}_runPhase1`
in the old cubed-sphere layout.

1. Convert each file with `GEOS_Restart_Utilities/convertOldCStoNewCS.py -i <file> -o <file>.nc`
   (for this case: `~/input/achem/voc/C12L72/new-style`).
2. Copy the restarts into `<data>/achem-voc-sa/checkpoints/2000-04-14T22:00:00/`:

   | MAPL2 capture | Destination |
   |---|---|
   | `ACHEM_import_before_runPhase1.nc` | `DataForACHEM_internal.nc` |
   | `ACHEM_internal_before_runPhase1.nc` | `ACHEM_internal.nc` |

3. Run the case by hand and compare with the "after" captures:

   ```
   export GEOS_BUILD=<fixture>/build-ifx-debug
   export DATA_ROOT=<data root>/GEOSagcm_GridComp/GEOSphysics_GridComp/GEOSchem_GridComp/ACHEM
   export WORK_DIR=<scratch>
   tools/run_case_by_hand.sh achem-voc-sa
   cd $WORK_DIR/achem-voc-sa && python3 cmpchk.py   # "Variables that differ: none"
   ```

   `cmpchk.py` (not used by ctest; `baseline_dir` names the converted
   capture) prints the min, max and norm of the difference of every variable
   in both files.
4. If nothing differs, copy `$WORK_DIR/achem-voc-sa/checkpoints/last/*.nc` to
   `<data>/achem-voc-sa/checkpoints/last/` and run `ctest -R achem` (a second
   run, compared exactly).
5. Publish the data to the shared regression-data tree and S3.

Run with the build's compiler environment loaded (`module purge; ml ifx-stack`).
