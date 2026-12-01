# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Added agent-oriented architecture documentation (`AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/decisions.md`)
- Added `ACHEM_StateSpecs.rc`, `ACHEM_GridComp.yaml` (also in `AMIP/`, `AMIP.20C/`), the standalone regression case `regression/achem-voc-sa` and `mapl3-porting-notes.md`

### Changed

- Ported ACHEM to MAPL3: specs from `ACHEM_StateSpecs.rc` (ACG), configuration from the component's YAML, internal tracers without the `ACHEM::` prefix and subscribed to the `TRADV`, `TRDIFF` and `MTR` services, MAPL3 error macros, private state and APIs; zero-diff with MAPL2 in the VOC configuration
- Dry deposition uses GOCART's `Process_Library` (`DryDeposition`) instead of Chem_Shared's `DryDepositionGOCART`, with the same constants

### Fixed

### Removed

- Removed `ACHEM_Registry.rc` (replaced by `ACHEM_StateSpecs.rc`)

### Deprecated

## [1.1.0] - 2026-03-13

### Changed

- ExtData.yaml file to use science quality QFED3 data beginning 11/27/25 specifically for x run testing

## [1.0.1] - 2025-09-09

### Fixed

- Port fix from split chem runs in v12. Mainly moves a timer

## [1.0.0] - 2023-08-25

### Added

- Initial release of ACHEM based on GEOSachem_GridComp code from GEOSchem_GridComp v1.15.0
  - NOTE: All references to `GEOSachem` or `GEOS_AChem` were converted to `ACHEM`
