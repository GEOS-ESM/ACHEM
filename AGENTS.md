# AGENTS.md: ACHEM

ACHEM is a GEOS Chemistry child gridded component: sulfur and ammonia
gas and aqueous chemistry for modal aerosol, VOC to secondary organic
aerosol, OCS loss. Branch `release/MAPL-v3`, verified against `30e63d0` (2026-11-06)
plus the MAPL3 port (branch `feature/bmauer/mapl3_port`, 2026-11-30).
Fixture: `components.yaml` @ `f50622d`, key `ACHEM`.

**Build status on this line:** ported to MAPL3 and built as a shared library
(`libACHEM.so`) when `@GEOSchem_GridComp/CMakeLists.txt` lists it
(`esma_add_subdirectories(GOCART ACHEM)`, GEOSchem_GridComp branch
`feature/bmauer/build-achem`). It runs only in its standalone regression case:
the Chemistry parent (`GEOS_ChemGridComp.F90`), which adds ACHEM, is MAPL2 code
and not compiled. Porting record: `mapl3-porting-notes.md`; read it before
changing the component, and record each decision there with its reason.

## Read first
- `mapl3-porting-notes.md`: the port, decisions, what is and is not tested.
- `docs/ARCHITECTURE.md`: map, entry points, state, switches, traps, observations (describes the MAPL2 code; the porting notes say what changed).
- `docs/decisions.md`: patterns seen in the code.
- Parent: `../docs/ARCHITECTURE.md` (Chemistry; how children are added, run phases, connections). `../AGENTS.md`.

## Where things are
- `ACHEM_GridCompMod.F90`: whole component; public `SetServices` only, plus the external `ACHEM_SetServices` for loading the library by name. Routines: `Initialize_`, `Run_` (one phase, `run`), `Finalize_`, `gas_chemistry`, `aqu_chemistry_fast`, `ocs_chemistry`.
- `ACHEM_StateSpecs.rc`: import, export and internal specs (ACG, `mapl_acg`); `COND` column on the switches. Do not edit the generated `ACHEM_*___.h`.
- `GACL_*Mod.F90`: constants, emissions, reaction rates, dry deposition helpers.
- `kpp/gas/`: generated KPP solver. Edit the `.kpp`, `.eqn`, `.spc` sources, not the `.f90`. `Main`, `Model`, `Initialize`, `mex_*` are not built.
- `ACHEM_GridComp.yaml`: the component's configuration (`gas_chemistry`, `aqueous_chemistry`, `voc_chemistry`, `ocs_chemistry`, ...). `ACHEM_GridComp.rc` is the MAPL2 form, kept for the App; `AMIP/`, `AMIP.20C/` have both (different volcano file; fire emission sources in `ACHEM_ExtData.rc`).
- `ACHEM_ExtData.rc`/`.yaml`.
- `regression/`: the standalone case `achem-voc-sa` and its tools (`regression/README.md`).

## Rules and traps
- Imports, internal tracers and most exports exist only for enabled switches. The shipped configuration has gas and aqueous chemistry off, so only the VOC part exists. Only that configuration is regression-tested; the other branches compile but have not been run in MAPL3.
- Tracers are internals with plain names (`VOC`, `SO2`, ...; MAPL2: `ACHEM::<name>`), subscribed to the `TRADV`, `TRDIFF` and `MTR` services (MAPL2: `FRIENDLYTO`). No MAM subscription yet (MAM not ported).
- Run_ has no alarm check: MAPL3 calls it when ACHEM's own alarm rings, and the time step `cdt` is the component's clock step (MAPL2: `ACHEM_DT`).
- Dry deposition is GOCART's `Process_Library` `DryDeposition`, called with `Chem_ConstMod`'s constants (`chem_grav`, `chem_cpd`, `chem_von_karman` in `GACL_ConstantsMod`), not MAPL's: the MAPL values change results.
- `ZLE` is remapped to `0:km` after the fetch (the dry deposition reads it through a pointer dummy).
- `aqu_chemistry` is compiled but not called; `aqu_chemistry_fast` is.
- Error handling: MAPL3 macros (`_RC`, `_STAT`, `_ASSERT`, `_RETURN`); `_RC`/`_STAT` cannot end a one-line `if`.
- Do not edit generated files or `CHANGELOG.md` by hand for documentation work.
- Every statement in `docs/` carries a citation or an *Inferred:* / *Unverified:* label; keep that when editing.

## Build and test
- Build the GEOSgcm fixture with ifx (`module purge; ml ifx-stack`); the library target is `ACHEM`.
- `ctest -R achem` runs `achem-voc-sa` (label `REGRESSION`). Its data is not yet published: until then set `LOCAL_REGRESSION_DATA_DIR` (read at configure time) to a root that holds it (staged in `~/regression-new-baseline` of the porter, bmauer), or the case passes without running. Results are compared only for ifx builds.
