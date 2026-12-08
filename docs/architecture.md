# Architecture and data flow

[Usage](../README.md) · [Recorded validation](validation.md) · [Historical cluster example](example.md)

Choose the disk calculation to run a small numerical experiment, the Hernquist calculation for AGAMA equilibrium sampling, or the saved cluster pages to inspect the existing visualisation.

## Directory responsibilities

| Path | Role |
|---|---|
| [src/galaxy_lab/cli.py](../src/galaxy_lab/cli.py) and [scripts/run_small.py](../scripts/run_small.py) | Parse arguments and select an existing calculation or archive audit |
| [models/](../src/galaxy_lab/models/) and [units/system.py](../src/galaxy_lab/units/system.py) | Model specifications, initial-state sampling and a common unit system |
| [backends/](../src/galaxy_lab/backends/) | Particle-state contracts and adapters for REBOUND or AGAMA |
| [runner/](../src/galaxy_lab/runner/) | Schedule evolution, diagnostics and output |
| [io/](../src/galaxy_lab/io/) | Tiered HDF5 v2 writer and archive integrity checks |
| [storage/hdf5.py](../src/galaxy_lab/storage/hdf5.py) | Separate V1 snapshot writer |
| [analysis/](../src/galaxy_lab/analysis/) and [validation/](../src/galaxy_lab/validation/) | Saved-state reading, mass assignment, diagnostics and analytic references |
| [data/cluster-example.h5](../data/cluster-example.h5) and [demo/](../demo/) | Retained cluster data and offline plots |
| [tools/plotly-vendor/](../tools/plotly-vendor/) | Plotting-library build recipe, separate from the physical calculation |

## Runnable disk path

`scripts/run_small.py` adds the source checkout to the import path and calls `cli.main()`. The `disk` command creates `ProtoplanetaryDiskSpec` and `DiskRunPolicy` from arguments. It checks the requested steps, work and archive-size limits before building schedules or creating a directory. `--dry-run` returns the resolved model, effective schedule and size estimate; a run calls `run_protoplanetary_disk()` in [the disk runner](../src/galaxy_lab/runner/protoplanetary_disk_pipeline.py).

The runner estimates output size and builds the sampling schedule. `sample_cold_keplerian_disk()` produces the initial particle state; `ReboundDiskBackend` initializes and advances REBOUND. The self-gravitating example uses Direct/leapfrog. The non-self-gravitating example uses WHFast; use the documented zero-softening setting for its analytic circular-orbit check.

`TieredHDF5WriterV2` stores full snapshots, accelerations, diagnostics and selected particle tracks on their corresponding time axes. A completed run writes:

| File in the chosen run directory | Use |
|---|---|
| `science_v2.h5` | Inspect particle states, identities, masses and stored diagnostics |
| `rebound_checkpoint.bin` | REBOUND state checkpoint, distinct from the scientific HDF5 |
| `manifest.json` | Model/run settings, budget, result status and archive audit |

The CLI requires a fresh ASCII relative output path for the checkpoint interface. [configs/small_disk.json](../configs/small_disk.json) lists reference arguments. Pass those values on the command line when selecting a run.

## Integrity and numerical checks

The `audit` command calls `audit_tiered_hdf5_v2()` to inspect archive structure, time axes, completeness and finite values. [scripts/verify_run.py](../scripts/verify_run.py) checks dataset dimensions and raw-array limits first, then recomputes forces and energy from the saved disk states and checks the relevant invariants or analytic orbit. Use its `--dry-run` to inspect sizes before pairwise allocation.

A diagnostic acceleration is distinct from an integrator's internal split-force workspace. The repaired `ReboundDiskBackend.accelerations()` evaluates physical diagnostic forces while retaining the live integration. The exact previous failure and recorded same-parameter comparisons are in the validation notes.

`tests/test_cli.py` checks previews, early parameter errors, existing destinations, missing dependencies and verifier allocation limits. The numerical checks in `verify_run.py` address the saved small-disk states. The separate AGAMA-dependent analytic modules require AGAMA to run.

## Other paths and version boundaries

The `hernquist` command previews its settings and AGAMA availability, and checks that dependency before creating run output. `runner/pipeline.py` uses AGAMA sampling, `ReboundBackend` evolution and the V1 `HDF5RunWriter` to write `science.h5`. Use the analysis `RunReader` for this V1 format. Use the tiered archive audit and `verify_run.py` for the V2 disk archive, `science_v2.h5`.

Open `demo/index.html` to view the saved cluster experiment. Its pages embed the plot arrays and load the adjacent Plotly library and local assets. [run-metadata.json](../demo/run-metadata.json) records the source hash, times, seeds and sampling. The disk CLI writes its own HDF5 and manifest; the cluster pages and their source HDF5 are a separate saved result.

Change model assumptions in `models/`, evolution behaviour in `backends/`, output scheduling in `runner/`, and storage/audit rules in `io/`. Change only HTML presentation when inspecting an existing view. Preserve the source data, schema, units and sampling metadata when comparing such revisions.
