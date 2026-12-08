# Recorded checks

## Retained cluster data and plots

The included HDF5 has 160 massive particles, two full snapshots and three diagnostic times. Its SHA-256 matches the retained archive. The local preparation independently compared every plotted spatial coordinate and mass in both frames against that HDF5. The 128-particle selection exactly matches seed 20260901. Integrating the displayed density over the grid recovers approximately `1e15 Msun` at each time.

The offline pages use the source-built custom bundle described in [vendor-build.md](vendor-build.md). They were checked at desktop and 390-pixel mobile widths in an isolated browser with external requests blocked. Playback, pause, slider selection and repeated rapid play/pause were exercised. The controls handle Plotly animation cancellation when a newer command interrupts playback; other animation failures remain visible. Plot data and numerical frames were retained when translating labels and adding animation controls. The static diagnostics stack vertically below 700 pixels; their numerical values and axis units are retained. Each page exposes render completion and resizes after that promise resolves. The source HDF5 contains English metadata and no personal filesystem paths.

## New Direct disk run

The recorded self-gravitating example uses one solar-mass star and 64 disk particles with a total disk mass of `1e-4 Msun`. Inner and outer radii are 10 and 100 AU. It uses 0.05 AU softening, leapfrog, 80 steps per inner orbit and 0.2 inner orbits, for 16 steps in total.

Five full snapshots, acceleration records, diagnostics and tracks were saved. Independent calculations used all 2,080 particle pairs for softened potential energy. Maximum relative energy drift was `3.4269160843e-8`, and angular-momentum drift was `3.6488949474e-16`. The checkpoint's positions, velocities and masses exactly matched the final snapshot. The original and initial English editions produced 26 exactly equal numerical datasets at the same settings.

## WHFast diagnostic repair

The original adapter called REBOUND's internal force refresh and wrote the result as the full inertial acceleration. WHFast in Jacobi coordinates omits the star/first-particle pair in that internal refresh because its Kepler split handles that interaction. The first massless disk particle consequently had a zero stored acceleration.

The repaired adapter evaluates the diagnostic acceleration from the current physical positions, masses, `G` and Plummer softening, summing all nonzero mass sources and excluding self-force. It leaves the live integrator and splitting flags untouched. For one massive star this calculation is linear in the particle count.

The repaired 65-particle example passed each particle's force check and the zero-softening analytic circular-orbit comparison. The first disk particle's maximum relative force difference was about `1.29e-16`; the full disk's maximum relative circular-orbit position difference was about `8.40e-16`. Only the acceleration dataset changed against the old same-parameter archive. The remaining 25 numerical datasets, including positions, velocities and diagnostics, were exactly equal. The Direct regression retained all 26 datasets exactly.

Separate zero and 0.05 AU softening probes checked the diagnostic against a full-force REBOUND memory copy and a softened point-mass formula. The probes also confirmed unchanged particle phase space, stored internal acceleration fields, time, timestep and splitting flag across diagnostic calls. The nonzero-softening probe checks the diagnostic definition at a state; use the zero-softening example for the analytic WHFast orbit check.

The old defective run and failed check are retained in the owner's preparation records. The strengthened verifier still detects that old error. Thresholds were retained and individual-particle errors were added.

## Runtime and source scope

The tested core environment uses Python 3.11, NumPy 2.4.6, h5py 3.16.0 and REBOUND 5.2.3. REBOUND's checkpoint path argument uses ASCII encoding in this version; the documented commands use fresh ASCII relative paths. The CLI checks the output path before starting.

Nineteen recovered modules were selected, with translated documentation and messages. Numerical expressions were compared before the targeted acceleration repair. The model registry also contains planning descriptions; the selected runnable examples are the documented disk paths. The preserved Hernquist path requires AGAMA and was checked to report that missing dependency before creating output. The source records and full preparation logs remain outside the publication candidate.
