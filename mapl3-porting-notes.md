# ACHEM MAPL3 porting notes

Status (2026-11-30): steps 0-9 done on branch `feature/bmauer/mapl3_port` (off `release/MAPL-v3` @ `5c68761`), not committed. ACHEM builds (ifx 2025.3 Debug) and its regression case `achem-voc-sa` (the shipped configuration: VOC chemistry only) matches the MAPL2 capture in every compared variable. The gas-phase, aqueous-phase and OCS branches are ported and compile, but are not run (no capture). Building ACHEM needs the GEOSchem_GridComp change of step 7 (branch `feature/bmauer/build-achem` there). Step 10 (wiring into the Chemistry parent) waits on the Chemistry port.

Resume here (2026-11-30): nothing is committed (ACHEM branch `feature/bmauer/mapl3_port`, GEOSchem_GridComp branch `feature/bmauer/build-achem`). The case's data is only in `~/regression-new-baseline/GEOSagcm_GridComp/GEOSphysics_GridComp/GEOSchem_GridComp/ACHEM` (not on `/ford1` or S3); the converted capture is in `~/input/achem/voc/C12L72/new-style`. `LOCAL_REGRESSION_DATA_DIR` is read when CMake configures, not by ctest, and the shell's default is `/ford1/share/gmao_SIteam/regression-data`: a build configured with it fails `achem/sync_data` (it tries to create `ACHEM` under `/ford1`, permission denied), as `build-debug` did on 2026-11-30. Re-run `cmake .` in the build directory with `LOCAL_REGRESSION_DATA_DIR=/home/bmauer/regression-new-baseline` first. Use `build-ifx-debug` (configured that way): `build-debug` is ifort 2021.13, where `run_case.cmake` runs the case without comparing. Next: commit, the two pull requests, publish the data (mathomp4 owns `/ford1`), captures for the untested branches (step 9).

Follows the Turbulence port (`GEOSgcm_GridComp`, `GEOSagcm_GridComp/GEOSphysics_GridComp/GEOSturbulence_GridComp/mapl3-porting-notes.md`) and the GOCART2G ports (`../@GOCART/ESMF/GOCART2G_GridComp/*/mapl3-porting-notes.md`), and the rules in the `GEOSgcm_GridComp` `AGENTS.md` ("Porting to MAPL3").

## Reference files
- Template component: `GEOSturbulence_GridComp/GEOS_TurbulenceGridComp.F90` (services, edge remap, external SetServices wrapper), `@GOCART/ESMF/GOCART2G_GridComp/SU2G_GridComp/SU2G_GridCompMod.F90` (private state, resources, volcano indices, grid coordinates)
- Template regression: `GEOSgwd_GridComp/regression/gwd-ncar-sa` (one phase), `GEOSturbulence_GridComp/regression/` (History activation, by-hand tools)

## Code overview (MAPL2, `develop` @ `5c68761`)

`ACHEM_GridCompMod.F90` (3870 lines) plus `GACL_*Mod.F90` and the KPP solver in `kpp/gas/`. One run phase. Parent: Chemistry (child `ACHEM`). No children. Details: `docs/ARCHITECTURE.md`.

The MAPL2 source here is `develop` @ `5c68761` except `GACL_ConstantsMod.F90` (`MAPL_Constants` instead of `MAPL_ConstantsMod`); the capture was made from the same ACHEM commit (`~/models/GEOS_dev_gcm`, MAPL `v2.74.0`, ifx 2025.3 Debug).

## Starting point (survey 2026-11-30)

| Item | Count |
|---|---|
| `MAPL_AddImportSpec` / `AddInternalSpec` / `AddExportSpec` | 40 / 9 / 13 hand-written + 82 from `ACHEM_Registry.rc` (old ACG) |
| `VLocationEdge` specs | 2 (`PLE`, `ZLE` imports) |
| `MAPL_GetPointer` | 139 |
| `ESMF_Config*` | 15 in SetServices (private `ACHEM_GridComp.rc`), plus the volcano table reader `GetVolcDailyTables` |
| `MAPL_TimerAdd` / `TimerOn` | 9 / 18 |
| `MAPL_UNDEF` | none |
| `FRIENDLYTO` | 9 internals (`DYNAMICS:TURBULENCE:MOIST`, 5 also `:MAM`) |
| MAPL2-only calls | `MAPL_GenericSetServices/Initialize/Finalize`, `MAPL_GetObjectFromGC`, `MAPL_Get` (run alarm, `LONS`, `LATS`, internal state), `MAPL_GetHorzIJIndex`, `MAPL_PackTime`, `ESMF_UserComp*InternalState` |
| Other dependency | `DryDepositionGOCART` from Chem_Shared (MAPL2, not built on this line) |

## ACHEM-specific MAPL3 issues

1. **Private configuration file.** MAPL2 loads `ACHEM_GridComp.rc` with `ESMF_ConfigLoadFile` (fixed name). Decision 2: the component's own YAML configuration.
2. **Internal names `ACHEM::<name>`.** MAPL3 does not check short names of fields (`is_valid_name` is applied to child names only), but `::` is not wanted in History's `<component>.<field>` syntax or in service bundles, and the MAPL2 capture already names the variables `VOC`, `VOCbiob`. Decision 3: plain names.
3. **`FRIENDLYTO`** becomes service subscriptions (decision 4).
4. **Run alarm.** MAPL2 `Run_` returns unless ACHEM's run alarm (`ACHEM_DT`) rings, and takes the time step from the alarm's ring interval. MAPL3 calls the user Run only when the component's alarm rings, and the component's clock step is its run interval: the alarm check goes, `cdt` comes from `MAPL_ClockGet(dt=)`.
5. **Chem_Shared.** `DryDepositionGOCART` (Chem_Shared, MAPL2, uses `Chem_Mod`) is not built on this line. Decision 1.
6. **Edge fields.** `PLE` goes only to assumed-shape (non-pointer) dummies, which are 1-based whatever the actual's bounds: no change. `ZLE` goes to `SO2_Emissions` (explicit `0:` lower bound, no change) and to the dry deposition (pointer dummy `hghte`, which keeps the actual's bounds and reads `hghte(:,:,km-1)`, `hghte(:,:,km)`): remapped to `0:km`.
7. **Exports whose names start with `_`** (`_DMS_gas`, ..., 12 with `mam_chem`): MAPL3 does not reject them, and they are fetched by explicit calls, not generated pointer names; kept as in MAPL2. Not checked: whether History or a checkpoint accepts them (netCDF reserves names starting with `_`).

## Steps

### 0. Branch and sources (2026-11-30)
Branch `feature/bmauer/mapl3_port` was identical to `release/MAPL-v3`; `develop` differs only in documentation. Nothing to sync.

### 1. MAPL2 capture (given)
`~/test_dev_gcm/achem_regression`: `ACHEM_{import,internal,export}_{before,after}_runPhase1`, old cubed-sphere layout, C12L72, from `~/test_dev_gcm` (`AGCM.rc`: `COMPONENT_TO_RECORD: ACHEM`; `HEARTBEAT_DT` and `ACHEM_DT` 450 s; start 21:00, capture at 22:00). Configuration: the shipped `ACHEM_GridComp.rc` (identical to `~/test_dev_gcm/RC/ACHEM_GridComp.rc`): gas and aqueous chemistry off, VOC on, OCS off. Imports: `AIRDENS`, `DELP`, `PLE`, `T`, `OH`, `CO_BIOMASS_VOC`, `CO_BF_VOC`, `CO_FS_VOC`; internals `VOC`, `VOCbiob`; exports MAPL2 had allocated: `pSOA_ANTHRO_VOC`, `pSOA_BIOB_VOC` (GOCART2G imports them) and the re-exported internals. Converted with `convertOldCStoNewCS.py` to `~/input/achem/voc/C12L72/new-style`.

### 2. Macro pass (2026-11-30)
All `.F90` sources except the generated KPP files, by script: `MAPL_Generic.h` -> `MAPL.h` (and `MAPL_Exceptions.h` dropped, `MAPL.h` includes it); `__RC__` -> `_RC`; `__STAT__` -> `_STAT`; `RETURN_(ESMF_SUCCESS)` -> `_RETURN(_SUCCESS)`; `VERIFY_` -> `_VERIFY`; `RC=STATUS)` + `VERIFY_` -> `_RC)`; `__Iam__` -> `integer :: status` and the `Iam = ...` lines removed (the five unused `status` then removed). One-line `if (...) deallocate(..., __STAT__)` (19) became block `if`s (`_STAT` expands to two statements). The `#ifdef DEBUG` blocks of `gas_chemistry` still call MAPL2's `write_parallel` and `MAPL_MaxMin(label, x)`; not compiled, left.

### 3. State specs (2026-11-30)
`ACHEM_StateSpecs.rc` (40 imports, 96 exports, 9 internals), one `mapl_acg` call (`IMPORT_SPECS EXPORT_SPECS INTERNAL_SPECS`; no pointer headers: Run_ keeps its explicit fetches, as MAPL2, which had them `#if(0)`'d). Includes in SetServices in MAPL2's order (imports, internals, exports).
- From the hand-written MAPL2 calls and the `ACHEM_Registry.rc` export table (82 rows), in order. `ACHEM_Registry.rc` is removed: MAPL2 generated only the export specs from it, and its import and internal tables did not match the code (`docs/ARCHITECTURE.md`, traps).
- The `if` blocks -> `COND` (`self%mam_chem`, `self%voc_chem`, `self%voc_chem .and. .not. self%mam_chem`, `self%ocs_chem`); `OH` is an import twice and an export twice under exclusive conditions, as in MAPL2.
- `MAPL_RestartSkip` -> `SKIP`; internals `FILL 0.0`, `ADD2EXPORT T`; `FRIENDLYTO` -> step 4. Long names become the standard names (as in the Turbulence specs).
- Checked: ACG generates 40/96/9 `MAPL_GridCompAddSpec` calls with the MAPL2 names, units, dims, staggers, restart modes and conditions.

### 4. SetServices (2026-11-30)
- Signatures as `I_SetServices`/`I_Run` (no `intent` on the ESMF arguments, `rc` `intent(out)`) for SetServices, Initialize_, Run_, Finalize_; extract_ simplified (no grid or config arguments, no unused `im`, `jm`).
- Private state: `_SET_NAMED_PRIVATE_STATE`/`_GET_NAMED_PRIVATE_STATE` (`AChem_State`), replacing `ESMF_UserCompSetInternalState`; the `ESMF_Config` and grid components of the state are gone (`volcanic_emiss_file` is now an allocatable string). Finalize_ no longer deallocates the state (MAPL allocated it).
- Resources (decision 2): `MAPL_GridCompGetResource` with MAPL2's keys without the colon and the same defaults; the keys MAPL2 required (no default) are still required; `aviation_vertical_layers` is a YAML list, asserted to have 4 values.
- Entry points: Initialize_, Run_ (`phase_name='run'`, the name a configurable Root runs), Finalize_.
- Services (decision 4).
- Dropped: `MAPL_TimerAdd`, `MAPL_GenericSetServices`.
- External `ACHEM_SetServices` at the end of the file, for loading the library by name (as `GWD_SetServices`).

### 5. Initialize_ and Finalize_ (2026-11-30)
No generic calls. Initialize_ keeps the volcano table reset and the H2O2 buffer (aqueous chemistry only). Not checked: whether the `H2O2` import holds data when MAPL3 calls Initialize_ (a `TODO` marks it).

### 6. Run_ (2026-11-30)
- Issue 4: the alarm check is removed; `cdt` from `MAPL_ClockGet(dt=)` (integer seconds; MAPL2: the alarm's ring interval in `real(r8)` seconds, the same value for 450 s); `nymd`, `nhms` from the clock's current time (MAPL2's `MAPL_PackTime` written out).
- `MAPL_Get(LONS=, LATS=)` -> `MAPL_GridGetCoordinates` (radians, `real(4)`, allocatable). The OH diurnal cycle depends on them, and matches MAPL2 bit for bit (step 9).
- `MAPL_GetHorzIJIndex` -> `MAPL_GeomGetHorzIJIndex(geom, ..., local_indices=.true.)` (as SU2G) into allocatable arrays, copied into the `volc_i`/`volc_j` pointers that `SO2_Emissions` takes. Not run (`mam_chem` only).
- 139 `MAPL_GetPointer` -> `MAPL_StateGetPointer` (same argument order); internal state from `MAPL_GridCompGetInternalState`; internal names without the `ACHEM::` prefix (decision 3); timers -> `MAPL_GridCompTimerStart/Stop`, names unchanged.
- Issue 6: `ZLE` remapped to `0:km` after the fetch (`zero_based_edges`).
- Dry deposition (decision 1): `DryDepositionGOCART(i1, i2, j1, j2, km, ...)` -> `GOCART2G_Process`'s `DryDeposition(km, ..., chem_von_karman, chem_cpd, chem_grav, ...)`. The two routines were compared line by line (`diff -w`): the same code apart from the argument list, the constants passed in (and `ObukhovLength2G` taking them likewise), and the local work arrays being allocated and zero-filled (every element is assigned before it is read in both). The constants are `Chem_ConstMod`'s (`grav` 9.80616, `cpd` 1004.16, `von_karman` 0.4), added to `GACL_ConstantsMod` as `chem_grav`, `chem_cpd`, `chem_von_karman`: `MAPL_GRAV` (9.80665) and `MAPL_CP` differ, so the MAPL constants would change results. As in MAPL2, the routine's `rc` is passed as Run_'s `rc` and not checked. Not run (`mam_chem` only).
- Physical constants: `MAPL_PI`, `MAPL_GRAV`, `MAPL_AVOGAD`, `MAPL_RUNIV`, `MAPL_AIRMW`, `MAPL_H2OMW`, `MAPL_O3MW`, `MAPL_TICE` have the same values in MAPL `v2.74.0` and on this line.
- Kept as in MAPL2: the pointers declared with `=> null()` are implicitly `save`d, so `if (.not. associated(q_OH))` (VOC without `mam_chem`) fetches `OH` only on the first call; this relies on the import keeping its memory.

### 7. Build (2026-11-30)
- `CMakeLists.txt`: `TYPE SHARED`; dependencies `Process_Library` (decision 1) instead of `Chem_Shared`; `mapl_acg`; the old `new_esma_generate_automatic_code` call removed; `regression/` added, and its YAML files are not installed.
- GEOSchem_GridComp (`../CMakeLists.txt`, branch `feature/bmauer/build-achem`): `esma_add_subdirectories(GOCART ACHEM)`. A separate pull request there.
- Builds with ifx 2025.3 Debug (`-check all`, `-warn unused`; `module purge; ml ifx-stack` as for the other ports) in a new build directory `build-ifx-debug` of the fixture (the existing `build-debug` is configured with ifort 2021.13). Remarks left: unused variables of the MAPL2 code (KPP, `aqu_chemistry*`, `gas_chemistry`), no warnings.

### 8. Configuration files (2026-11-30)
`ACHEM_GridComp.yaml`, `AMIP/ACHEM_GridComp.yaml`, `AMIP.20C/ACHEM_GridComp.yaml`: the `.rc` files' keys and values in YAML (the AMIP variants differ only in `volcanoes`). The `.rc` files are kept for MAPL2 and the App until the App is ported.

### 9. Standalone regression (2026-11-30)
`regression/` (own data path `GEOSagcm_GridComp/GEOSphysics_GridComp/GEOSchem_GridComp/ACHEM`), case `achem-voc-sa`; details in `regression/README.md`.
- Root: `DataForACHEM` (the 8 imports, restarted from the capture's import state, re-exported) and `ACHEM`; C12L72; one 450 s step from 22:00.
- History activates the two exports MAPL2 had allocated (`pSOA_ANTHRO_VOC`, `pSOA_BIOB_VOC`); not activated, so not compared: `OH` (diurnally scaled) and `pSOA_*_VOC_MMRday`.
- Results (ifx Debug): `cmpchk.py` finds no difference in any of the 10 compared variables (imports `AIRDENS`, `DELP`, `PLE`, `T`; internals `VOC`, `VOCbiob`; exports `VOC`, `VOCbiob`, `pSOA_ANTHRO_VOC`, `pSOA_BIOB_VOC`). The internals and exports differ from the "before" capture, so the step did act. `OH` and `CO_*` are `RESTART: SKIP` imports and are not in the checkpoint.
- Data staged in `~/regression-new-baseline/GEOSagcm_GridComp/GEOSphysics_GridComp/GEOSchem_GridComp/ACHEM/achem-voc-sa` (inputs from the capture, `checkpoints/last` from the MAPL3 run). `ctest -R achem` passes against it (second run bit-identical).
- Not checked: gas and aqueous chemistry, OCS chemistry, volcanic emissions, dry deposition, `apply_diurnal_cycle: false`, `ACHEM_DT` longer than the model step. Each needs its own capture and case.

### 10. Wiring (blocked on the Chemistry port)
The Chemistry parent (`GEOS_ChemGridComp.F90`) adds ACHEM and connects it (`docs/ARCHITECTURE.md`, section 3): `CHEMENV` fields, oxidants from `PCHEM`/`GMICHEM`/`STRATCHEM`, ACHEM's exports and tracers to `MAM`, `MATRIX`, `CARMA`, `GOCART2G`. MAPL2 renamed `ACHEM::SO2` etc. on connection; with decision 3 the names are plain. The parent must also set ACHEM's run interval (MAPL2 `ACHEM_DT`) in ACHEM's child configuration.

## Open items
- GEOSchem_GridComp pull request (step 7), and an ACHEM pull request into `release/MAPL-v3` (labels `0 diff`, `MAPL3`).
- Publish the regression data to `/ford1/share/gmao_SIteam/regression-data` and S3; until then the case passes without running.
- Captures and cases for the untested branches (step 9).
- Service subscriptions with plain names: ACHEM's `SO2`, `DMS`, `MSA` have the same short names as SU2G's internals, so with `mam_chem` on both would put members of the same name into `TRADV`/`TRDIFF`/`MTR` (the naming-collision risk of the Turbulence notes, issue 2).
- MAM subscription (`TODO` in SetServices): MAM is not ported.

## Decisions
1. **DECIDED (2026-11-30) - dry deposition from GOCART's `Process_Library`.** Options were: GOCART2G_Process's `DryDeposition` (chosen), a copy of `DryDepositionGOCART` in ACHEM, or porting Chem_Shared. GOCART2G itself does not use Chem_Shared (its components depend on GOCART's `Chem_Shared2G` and `Process_Library`), and `DryDeposition` is the same code (step 6). To stay bit-for-bit, ACHEM passes `Chem_ConstMod`'s constants, not MAPL's.
2. **DECIDED (2026-11-30) - configuration in the component's YAML**, read with `MAPL_GridCompGetResource`, as the GOCART instance files; not `ESMF_ConfigLoadFile` on the `.rc`.
3. **DECIDED (2026-11-30) - internal names without the `ACHEM::` prefix** (`VOC`, `SO2`, ...): matches the capture and GOCART's naming. Consequence: the collision risk in the open items.
4. **DECIDED (2026-11-30) - `FRIENDLYTO='DYNAMICS:TURBULENCE:MOIST'` -> subscriptions to `TRADV`, `TRDIFF` and `MTR`** (standard names `advected_quantities`, `turbulently_diffused_quantities`, `tracers_for_moist`), one each with the tracers of the enabled parts; nothing for `MAM` (not ported, `TODO`). Unconnected subscriptions are accepted, so the standalone case has none connected.
5. **DECIDED (2026-11-30) - port every branch, test the VOC configuration only**, for lack of captures of the others.
6. **DECIDED (2026-11-30) - regression case in this repository** (`regression/`), as GWD and Turbulence keep theirs beside the code.
