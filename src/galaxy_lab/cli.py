"""Small command-line entry points into the recovered production pipelines.

AGAMA equilibrium sampling remains an optional, separately installed dependency.
Density outputs represent particle mass statistics, not hydrodynamic cells.
"""
from __future__ import annotations
import argparse
from dataclasses import asdict
import json
from pathlib import Path


def _new_directory(path: Path) -> Path:
    # REBOUND's Python checkpoint API encodes the supplied filename as ASCII.
    # Relative ASCII paths also work when the checkout itself has a Unicode path.
    try:
        str(path).encode('ascii')
    except UnicodeEncodeError as exc:
        raise ValueError('REBOUND checkpoints require an ASCII path argument; use an ASCII relative output path.') from exc
    if path.exists():
        raise FileExistsError(f'Output already exists: {path}; choose a new directory.')
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    disk = sub.add_parser('disk', help='Run the recovered REBOUND/HDF5 v2 disk pipeline.')
    disk.add_argument('--output', type=Path, required=True)
    disk.add_argument('--particles', type=int, default=64, help='Disk particles; one star is added.')
    disk.add_argument('--orbits', type=float, default=0.2, help='Duration in inner-edge orbital periods.')
    disk.add_argument('--steps-per-orbit', type=int, default=80)
    disk.add_argument('--seed', type=int, default=42)
    disk.add_argument('--self-gravity', action='store_true')
    disk.add_argument('--softening-au', type=float, default=0.05)
    disk.add_argument('--profile', choices=['power_law', 'tapered_similarity'], default='power_law')
    hernquist = sub.add_parser('hernquist', help='Run recovered AGAMA equilibrium sampling and REBOUND evolution.')
    hernquist.add_argument('--output', type=Path, required=True)
    hernquist.add_argument('--particles', type=int, default=128)
    hernquist.add_argument('--seed', type=int, default=42)
    hernquist.add_argument('--dt-myr', type=float, default=0.001)
    hernquist.add_argument('--duration-myr', type=float, default=0.01)
    audit = sub.add_parser('audit', help='Read-only full integrity audit of a tiered v2 HDF5 archive.')
    audit.add_argument('archive', type=Path)
    args = parser.parse_args(argv)
    if args.command == 'disk':
        from galaxy_lab.models.protoplanetary_disk import ProtoplanetaryDiskSpec
        from galaxy_lab.runner.protoplanetary_disk_pipeline import DiskRunPolicy, run_protoplanetary_disk
        output = _new_directory(args.output)
        spec = ProtoplanetaryDiskSpec(n_particles=args.particles, seed=args.seed,
            self_gravity=args.self_gravity, softening_au=args.softening_au,
            steps_per_inner_orbit=args.steps_per_orbit, radial_profile=args.profile)
        cadence = args.orbits / 4.0
        policy = DiskRunPolicy(total_inner_orbits=args.orbits,
            snapshot_every_orbits=cadence, diagnostic_every_orbits=cadence,
            acceleration_every_orbits=cadence, track_count=min(16, args.particles + 1),
            maximum_uncompressed_gib=0.1)
        result = run_protoplanetary_disk(spec, policy, output)
    elif args.command == 'hernquist':
        from galaxy_lab.backends.agama_backend import AgamaBackend
        from galaxy_lab.models.specs import HernquistComponent, SimulationSpec
        from galaxy_lab.runner.pipeline import run_v1
        output = _new_directory(args.output)
        # Check the optional dependency before creating an output directory.
        AgamaBackend()
        spec = SimulationSpec(components=(HernquistComponent('halo', 1e8, 1.0, args.particles),),
            dt_myr=args.dt_myr, duration_myr=args.duration_myr, softening_kpc=0.02,
            output_every_steps=1, seed=args.seed, gravity='direct')
        output.mkdir(exist_ok=False)
        result = run_v1(spec, output)
        result['spec'] = asdict(spec)
        (output / 'manifest.json').write_text(json.dumps(result, indent=2) + '\n')
    else:
        from galaxy_lab.io.tiered_hdf5_audit import audit_tiered_hdf5_v2
        result = audit_tiered_hdf5_v2(args.archive, require_complete=True)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
