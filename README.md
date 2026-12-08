# Galaxy phase-space laboratory

I wanted to connect a gravitational model to its particle evolution, diagnostics and interactive views. This project explores collisionless N-body systems and the practical work needed to keep the model, numerical settings and plotted quantities understandable together.

[Architecture and file/data flow](docs/architecture.md)

Open the [offline demonstration](demo/index.html) to inspect positions, phase space, particle mass density and global diagnostics from a retained small cluster experiment. The pages and Plotly library load from local files.

## Start with a question, then choose a path

This project is for readers who want to inspect how a collisionless gravity model becomes particle data and plotted quantities. One reader may only need to inspect the saved cluster example; another may want to run a small disk calculation and compare its forces, orbits and diagnostics with known references.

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

Use the exact commands under “Run the selected production code” below. Choose the self-gravitating Direct path or the zero-softening WHFast example according to the question. Particle count, duration, timestep and softening are inputs, not plot styling choices.

The run produces `science_v2.h5`, a checkpoint and a manifest in the chosen directory. Run the archive audit and the separate verifier against that HDF5. Inspect reported forces and diagnostic quantities before increasing particle count or duration. The command does not replace the historical cluster demonstration with new plots: those pages belong to the separate retained cluster run.

## Design choices and iteration

Model specifications and a common unit system feed the backend; the HDF5 output retains particle states and diagnostics for later inspection. This allows a reader to question the plotted quantity without changing the integration. Fixed sampling seeds make the scatter sample reproducible, while density records its own mass weighting and sampling policy.

The offline views share one local plotting library, so the stored example can be inspected without a network connection. Playback and time controls expose the existing frames. The documented CLI refuses an existing output directory, preserving a previous run for comparison.

The diagnostic repair is a concrete iteration: a force check found that the first WHFast disk particle had a zero saved acceleration. The adapter now evaluates the full diagnostic force from physical positions and masses. Stored trajectories and the live integrator were retained; [the validation record](docs/validation.md) explains the same-parameter comparisons and remaining scope. An unrun AGAMA-dependent path is identified separately from the tested disk examples.


```mermaid
flowchart LR
  M[Local model and initial conditions] --> R[Direct or REBOUND evolution]
  R --> H[Local HDF5 snapshots and diagnostics]
  H --> V[Independent numerical checks]
  H --> P[Local position, phase-space and density views]
  V --> C[Compare physical and numerical choices]
  P --> C
```

## My contribution

I organised AI-assisted work on model choices, initial conditions, numerical experiments and HTML visualisations. I reviewed which quantities the plots represent, the units and particle-sampling choices, and the checks needed to interpret a run. AI assistants implemented and revised code and helped organise the experiment records. The mathematical and physical decisions were part of the work I wanted to understand and present.

## From a model to a view

The original laboratory contains typed model specifications, unit conversion, initial-condition generation, REBOUND evolution, HDF5 storage, diagnostics and plot exporters. AGAMA is used in some model families to construct initial conditions. Particle snapshots provide positions, velocities, masses and stable identifiers. Derived views then apply explicit sampling and mass-weighted binning.

The physics here is collisionless particle gravity. A density voxel contains a sum of particle mass weights divided by its volume. Its value is a statistic of the snapshot; pressure and gas thermodynamics are outside this model.

| View | Question it helps inspect |
|---|---|
| Position space | Where are the particles and how does the sampled distribution change? |
| Cylindrical phase space | How do radius, radial velocity and azimuthal velocity relate? |
| Mass density | What mass is assigned to each spatial bin? |
| Energy and angular momentum | How do global diagnostics change during the saved integration? |

## The retained cluster demonstration

The included example contains 160 particles and two saved times, 0 and approximately 20 Myr. The scatter view uses a fixed sample of 128 particles. Density uses all 160 particles on a 12-cell-per-axis grid. The stored integrated mass is approximately `1e15 Msun` at both times. Read [the example notes](docs/example.md) before interpreting the sampling and density values.

The presentation preparation translated labels, built a shared local Plotly bundle for the required trace types and added working Play/Pause and time controls. Numerical arrays and saved frame data were retained. The original example provides a compact way to inspect the data path and views; longer integrations and convergence studies have their own settings and records.

## Run the selected production code

The source selection retains the actual model, unit, REBOUND, HDF5 and diagnostic implementation. From the repository root, create an environment and install the tested dependencies:

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-tested.txt
.venv/bin/python scripts/run_small.py disk --self-gravity --particles 64 --orbits 0.2 --steps-per-orbit 80 --output runs/direct-check-001
.venv/bin/python scripts/run_small.py audit runs/direct-check-001/science_v2.h5
.venv/bin/python scripts/verify_run.py runs/direct-check-001/science_v2.h5
```

Choose a new ASCII relative output path for every run. The pipeline writes snapshots, accelerations, diagnostics, tracks, a checkpoint and a manifest. The separate verifier recalculates energy and forces from the saved particle states.

For the non-self-gravitating circular-orbit example:

```sh
.venv/bin/python scripts/run_small.py disk --softening-au 0 --output runs/whfast-check-001
.venv/bin/python scripts/verify_run.py runs/whfast-check-001/science_v2.h5
```

The recorded examples use one star and 64 disk particles over 16 steps. The self-gravitating Direct run passed archive checks, independent force/energy calculations and checkpoint comparison. The WHFast example passed individual-particle force and analytic circular-orbit checks after the diagnostic repair described in [validation notes](docs/validation.md). These are short numerical and software checks; particle-number and timestep convergence require separate experiments.

The retained Hernquist production path uses AGAMA for equilibrium sampling. It requires a separate [AGAMA installation](https://github.com/GalacticDynamics-Oxford/Agama/blob/master/INSTALL), which was unavailable in the preparation environment.

The offline cluster example belongs to a separate historical run. Its [metadata](demo/run-metadata.json) and [source HDF5](data/cluster-example.h5) identify the actual frame times, sampling seeds, masses and source hash.

## Reading the code and the result

Start with the model and units, then follow the selected backend into the run and HDF5 writer. The plot should be interpretable from the stored arrays and metadata. Numerical checks should address the specific model: an analytic orbit, force comparison, conservation diagnostic or convergence experiment as appropriate.

The source records include exploratory branches and small verification runs. Each result is described using its own model, particle count and time span. The included two-frame plot is a software and data-inspection example.

## Third-party software

[REBOUND](https://rebound.readthedocs.io/) supplies N-body integration, and [AGAMA](https://github.com/GalacticDynamics-Oxford/Agama) supplies selected galactic modelling tools. The offline pages use Plotly.js under the MIT licence; its notice is included in [demo/assets/LICENSE.plotly.txt](demo/assets/LICENSE.plotly.txt). [Custom bundle and third-party notices](docs/vendor-build.md) record the selected upstream modules and build.

This is a local publication candidate for the owner's review. A distribution licence for the project's own code and materials remains to be selected.

### Complete licence texts for embedded dependencies

The retained custom-bundle notices include the weak-map Apache-2.0 attribution and numeric.js MIT declaration. The accompanying [Apache License 2.0](docs/assets/LICENSE.apache-2.0.txt) and [numeric.js licence](docs/assets/LICENSE.numeric.txt) retain the complete texts in this repository. Existing Plotly and dependency notices remain in `demo/assets/`; keep these files together when distributing the offline views. The numeric.js text comes from the original project's public licence file, and the Apache text from the Apache Software Foundation.
