# Galaxy phase-space laboratory

I wanted to follow a gravitational model from its initial conditions through particle motion to plots I could inspect. Run a small collisionless N-body calculation or inspect the saved cluster views.

[Architecture and file/data flow](docs/architecture.md)

Open the [offline demonstration](demo/index.html) to inspect positions, phase space, particle mass density and global diagnostics from a retained small cluster experiment. The pages and Plotly library load from local files.

## Inspect the cluster or run a disk calculation

Open the saved cluster example to inspect particle data and plotted quantities, or run a small disk calculation to check forces, orbits and diagnostics against the supplied references.

### Inspect the saved cluster without running a simulation

Download the repository and open [demo/index.html](demo/index.html) locally. GitHub's source preview displays HTML as code; the plots are designed to open in a browser from the local copy, with their adjacent assets.

1. Open a position view and use its Play, Pause and time slider controls to move between the saved states. Drag a 3D view to rotate it and scroll to zoom.
2. Compare a phase-space projection with the position view to inspect how the same retained sample relates position and velocity.
3. Open mass density and the energy/angular-momentum plots. Use [the metadata](demo/run-metadata.json) and [example notes](docs/example.md) to check units, particle counts and sampling before interpreting a visual change.

These are the actual retained plots, with numeric arrays embedded in the pages:

| Existing result | What to inspect |
|---|---|
| [3D positions](demo/spatial_3d_animation.html) and [x-y projection](demo/spatial_xy_animation.html) | Fixed sampled particle positions at the saved times |
| [3D phase space](demo/phase_space_3d_animation.html) | The phase-space view defined by the stored axes |
| [Radius–radial velocity](demo/phase_space_r_vr_animation.html) and [radius–azimuthal velocity](demo/phase_space_r_vphi_animation.html) | Cylindrical position/velocity relationships |
| [3D mass density](demo/mass_density_3d_animation.html) | Mass weights assigned to the display grid |
| [Energy and angular momentum](demo/energy_angular_momentum.html) | Global diagnostics over the retained calculation |

### Run and inspect a small disk calculation

Use the commands under “Run a small disk simulation” below. Choose the self-gravitating Direct example to include interactions between disk particles, or the zero-softening WHFast example for the analytic circular-orbit check. Set particle count, duration, timestep and softening before starting the integration.

The run writes `science_v2.h5`, a checkpoint and a manifest in the chosen directory. Run the archive audit and the separate verifier on that HDF5, then inspect the force and diagnostic checks before increasing particle count or duration. Use `demo/index.html` to view the separately saved cluster experiment.

## Design choices and iteration

Model specifications and a common unit system feed the backend; the HDF5 output retains particle states and diagnostics for later inspection. This allows a reader to question the plotted quantity without changing the integration. Fixed sampling seeds make the scatter sample reproducible, while density records its own mass weighting and sampling policy.

The offline views share a local plotting library. Use playback and time controls to inspect their saved frames. The CLI refuses an existing output directory so each run keeps its own settings and results.

A force check found a zero saved acceleration for the first WHFast disk particle. The adapter now calculates the full diagnostic force from physical positions and masses. The [validation record](docs/validation.md) describes that repair and the comparisons confirming unchanged trajectories. The separate Hernquist calculation requires AGAMA, which was unavailable in the preparation environment.


```mermaid
flowchart LR
  M[Disk model and initial conditions] --> R[REBOUND evolution]
  R --> H[Disk HDF5 snapshots and diagnostics]
  H --> V[Independent numerical checks]
  S[Saved cluster HDF5] --> P[Offline cluster views]
  V --> C[Compare physical and numerical choices]
  P --> C
```

## My contribution

I chose the physical questions and model comparisons, planned the numerical experiments and defined how the results should be displayed. I checked the plotted quantities, units, particle sampling and numerical results. I use AI to help write, revise and check code and organise experiment records, so I can compare ideas and improve the tools more efficiently.

## From a model to a view

Model specifications and unit conversion determine the initial conditions and REBOUND evolution. The disk calculation saves particle states and diagnostics to HDF5; the Hernquist path uses AGAMA to construct equilibrium initial conditions. The separately saved cluster pages show positions, velocities and mass-weighted density using the sampling recorded in their metadata.

The model uses collisionless particle gravity. Each density voxel contains the sum of its particle mass weights divided by its volume. This grid describes a saved snapshot; the integration evolves particle positions and velocities, with no gas pressure or thermodynamics.

| View | Question it helps inspect |
|---|---|
| Position space | Where are the particles and how does the sampled distribution change? |
| Cylindrical phase space | How do radius, radial velocity and azimuthal velocity relate? |
| Mass density | What mass is assigned to each spatial bin? |
| Energy and angular momentum | How do global diagnostics change during the saved integration? |

## The retained cluster demonstration

The included example contains 160 particles and two saved times, 0 and approximately 20 Myr. The scatter view uses a fixed sample of 128 particles. Density uses all 160 particles on a 12-cell-per-axis grid. The stored integrated mass is approximately `1e15 Msun` at both times. Read [the example notes](docs/example.md) before interpreting the sampling and density values.


## Run a small disk simulation

From the repository root, create an environment and install the tested dependencies:

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-tested.txt
.venv/bin/python scripts/run_small.py disk --self-gravity --particles 64 --orbits 0.2 --steps-per-orbit 80 --output runs/direct-check-001 --dry-run
.venv/bin/python scripts/run_small.py disk --self-gravity --particles 64 --orbits 0.2 --steps-per-orbit 80 --output runs/direct-check-001
.venv/bin/python scripts/run_small.py audit runs/direct-check-001/science_v2.h5
.venv/bin/python scripts/verify_run.py runs/direct-check-001/science_v2.h5 --dry-run
.venv/bin/python scripts/verify_run.py runs/direct-check-001/science_v2.h5
```

Choose a new ASCII relative output path for every run. The pipeline writes snapshots, accelerations, diagnostics, tracks, a checkpoint and a manifest. The separate verifier recalculates energy and forces from the saved particle states.

Inspect the run preview before starting. It lists the selected model and integrator, effective duration, saved-time counts and estimated scientific-array size. Duration and output spacing are rounded to integration steps: for example, `--orbits 0.21 --steps-per-orbit 80` gives 17 steps and an effective duration of 0.2125 inner orbits. A request that rounds to zero steps is rejected.

Use `--save-every-orbits` to set the spacing for saved states, accelerations and diagnostics. The default is one quarter of the requested duration, rounded to steps, with initial and final states included. Fewer saved times reduce archive size and diagnostic work. Keep the timestep and output schedule recorded when comparing calculations.

The run entry defaults to a limit of 100,000 integration steps and 10,000,000 particle pairs multiplied by steps. Exact energy diagnostics also evaluate particle pairs at saved diagnostic times. The disk array-size estimate is limited to 0.1 GiB. Inspect the preview before explicitly adjusting `--max-steps`, `--max-pair-steps` or `--max-output-gib`. File metadata and working arrays use additional space.

The verifier preview reads dataset dimensions and raw-array sizes before pairwise allocation. Its default limits are 512 particles, 128 full snapshots and 128 MiB of raw input arrays; `--max-particles`, `--max-snapshots` and `--max-input-mib` select explicit limits. Pairwise force recomputation also allocates distance and acceleration arrays. Start with a small archive when checking a new configuration.

For the non-self-gravitating circular-orbit example:

```sh
.venv/bin/python scripts/run_small.py disk --softening-au 0 --output runs/whfast-check-001
.venv/bin/python scripts/verify_run.py runs/whfast-check-001/science_v2.h5
```

The recorded examples use one star and 64 disk particles over 16 steps. The self-gravitating Direct run passed archive checks, independent force/energy calculations and checkpoint comparison. The WHFast example passed individual-particle force and analytic circular-orbit checks after the diagnostic repair described in [validation notes](docs/validation.md). These are short numerical and software checks; particle-number and timestep convergence require separate experiments.

The Hernquist calculation uses AGAMA for equilibrium sampling. It requires a separate [AGAMA installation](https://github.com/GalacticDynamics-Oxford/Agama/blob/master/INSTALL), which was unavailable in the preparation environment. Inspect its settings and dependency availability first:

```sh
.venv/bin/python scripts/run_small.py hernquist --output runs/hernquist-001 --dry-run
```

The offline cluster example has its own [metadata](demo/run-metadata.json) and [source HDF5](data/cluster-example.h5), including frame times, sampling seeds, masses and the source hash.

Run the CLI, input and allocation-limit checks with `.venv/bin/python -m unittest discover -s tests -v`.

## Reading the code and the result

Start with the model and units, then follow the selected backend into the run and HDF5 writer. The plot should be interpretable from the stored arrays and metadata. Numerical checks should address the specific model: an analytic orbit, force comparison, conservation diagnostic or convergence experiment as appropriate.

Use each result's model, particle count and time span when comparing runs. The included cluster pages show the saved states at two times; the disk examples have their own numerical checks.

## Third-party software

[REBOUND](https://rebound.readthedocs.io/) supplies N-body integration, and [AGAMA](https://github.com/GalacticDynamics-Oxford/Agama) supplies selected galactic modelling tools. The offline pages use Plotly.js under the MIT licence; its notice is included in [demo/assets/LICENSE.plotly.txt](demo/assets/LICENSE.plotly.txt). [Custom bundle and third-party notices](docs/vendor-build.md) record the selected upstream modules and build.

A licence for this project's own code and materials has not yet been selected.

### Complete licence texts for embedded dependencies

The retained custom-bundle notices include the weak-map Apache-2.0 attribution and numeric.js MIT declaration. The accompanying [Apache License 2.0](docs/assets/LICENSE.apache-2.0.txt) and [numeric.js licence](docs/assets/LICENSE.numeric.txt) retain the complete texts in this repository. Existing Plotly and dependency notices remain in `demo/assets/`; keep these files together when distributing the offline views. The numeric.js text comes from the original project's public licence file, and the Apache text from the Apache Software Foundation.
