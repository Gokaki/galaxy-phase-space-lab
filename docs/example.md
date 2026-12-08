# Retained cluster example

## Data and sampling

The offline pages originate from a saved HDF5 v2 cluster experiment. Its source SHA-256 is `ef04b964a6832a83806707d4691d94dbd37f0318c309a3b377d4f7bc7c03bcaa`.

The example has 160 particles, with saved times of 0 and approximately 20 Myr. The scatter selection contains 128 particles, using seed `20260901`. Density uses all 160 particles, with its own recorded selection seed `20260902`; the full and sampled mass sums are both `1e15 Msun`, so the rescaling factor is one. The grid has 12 cells along each axis.

The mass-density quantity is `sum(particle_mass_weight)/cell_volume`, displayed in solar masses per cubic megaparsec. The saved integrated masses are `1e15` and `1000000000000000.1` solar masses. The difference is consistent with numerical summation at this scale.

In this cluster example, density uses the dynamical particle masses stored in the source HDF5. Changing a plotting sample leaves the saved simulated trajectories unchanged. The voxel grid is calculated from a snapshot and does not participate in the integration. The exact HDF5 source is included as `data/cluster-example.h5`.

## Interactions

Each animated page includes Play, Pause and a time slider. There are two available times. The 3D views support the standard Plotly rotation and zoom controls. The global diagnostic page is a static plot.

During local preparation, all pages loaded in an isolated offline browser. The animated pages advanced to the second time, paused and returned to the first time with the slider. Labels were translated to English, while non-text plot data and saved frames were compared with the original export.

## What the example demonstrates

The pages make the connection between saved particle data, sampling, density estimation and interactive views inspectable. Model validation requires the corresponding initial-condition, force and integration checks. This compact example supplies a specific data/view case; numerical execution checks are documented with the selected source package.

## Presentation changes

Plot labels were translated to English and Play/Pause controls were added to the archived frames. The pages share a local custom Plotly 4.0.0 bundle containing scatter, scatter3d and volume, built from upstream source with English defaults. Unused calendar and geographic modules are excluded. [Build and attribution notes](vendor-build.md) record the source, dependencies and checks. Data arrays and numerical frame values were retained.
