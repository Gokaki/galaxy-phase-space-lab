# Retained cluster example

## Data and sampling

The offline pages originate from a saved HDF5 v2 cluster experiment. Its source SHA-256 is `ef04b964a6832a83806707d4691d94dbd37f0318c309a3b377d4f7bc7c03bcaa`.

The example has 160 particles, with saved times of 0 and approximately 20 Myr. The scatter selection contains 128 particles, using seed `20260901`. Density uses all 160 particles, with its own recorded selection seed `20260902`; the full and sampled mass sums are both `1e15 Msun`, so the rescaling factor is one. The grid has 12 cells along each axis.

The mass-density quantity is `sum(particle_mass_weight)/cell_volume`, displayed in solar masses per cubic megaparsec. The saved integrated masses are `1e15` and `1000000000000000.1` solar masses. The difference is consistent with numerical summation at this scale.

In this cluster example, density uses the dynamical particle masses stored in the source HDF5. Changing a plotting sample leaves the saved simulated trajectories unchanged. The voxel grid is calculated from a snapshot and does not participate in the integration. The exact HDF5 source is included as `data/cluster-example.h5`.

## Interactions

Each animated page includes Play, Pause and a time slider. There are two available times. The 3D views support the standard Plotly rotation and zoom controls. The global diagnostic page is a static plot.

The recorded offline browser check opened each page, advanced animations to the second time, paused them and returned to the first time with the slider. The plotted data and saved frames matched the original export.

## What the example demonstrates

Use the position and phase-space views to follow the fixed particle sample between saved states. Use mass density to inspect mass assigned to each grid cell, and the diagnostic page to inspect global energy and angular-momentum drift. The [validation notes](validation.md) describe the source-data comparison and the separate numerical checks for the disk calculations.

## Presentation changes

The pages use English labels, Play/Pause controls and a shared local Plotly 4.0.0 bundle with scatter, scatter3d and volume. The [build and attribution notes](vendor-build.md) describe its upstream source, selected modules and licences. View-specific notes explain particle sampling or density weights, and phase-space hover labels name the quantities and units. Data arrays and numerical frame values are retained.
