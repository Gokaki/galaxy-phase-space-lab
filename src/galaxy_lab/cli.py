"""Run a small particle disk or Hernquist model, or inspect a local HDF5 archive."""
from __future__ import annotations
import argparse
from dataclasses import asdict
import json
import math
from importlib.util import find_spec
from pathlib import Path


def _new_directory(path: Path) -> Path:
    # REBOUND's Python checkpoint API encodes the supplied filename as ASCII.
    # Relative ASCII paths also work when the checkout itself has a Unicode path.
    try:
        str(path).encode('ascii')
    except UnicodeEncodeError as exc:
        raise ValueError('REBOUND checkpoints require an ASCII path argument; use an ASCII relative output path.') from exc
    if path.exists() or path.is_symlink():
        raise FileExistsError(f'Output already exists: {path}; choose a new directory.')
    return path


def _check_work(particles, steps, args):
    if steps < 1:
        raise ValueError('The duration rounds to zero integration steps. Increase duration or reduce the timestep.')
    if args.max_steps < 1 or args.max_pair_steps < 1:
        raise ValueError('Step and work limits must be positive integers.')
    if steps > args.max_steps or steps >= 2**63:
        raise ValueError(f'Requested integration steps: {steps}; limit is {args.max_steps}. Shorten duration or explicitly raise --max-steps.')
    pair_steps = particles * (particles - 1) // 2 * steps
    if pair_steps > args.max_pair_steps:
        raise ValueError(f'Particle pairs × steps is {pair_steps}; limit is {args.max_pair_steps}. Reduce particles/duration or explicitly raise --max-pair-steps.')
    return pair_steps


def _disk_settings(args):
    from galaxy_lab.models.protoplanetary_disk import ProtoplanetaryDiskSpec
    from galaxy_lab.runner.protoplanetary_disk_pipeline import DiskRunPolicy, estimate_disk_run_budget
    spec = ProtoplanetaryDiskSpec(n_particles=args.particles, seed=args.seed,
        self_gravity=args.self_gravity, softening_au=args.softening_au,
        steps_per_inner_orbit=args.steps_per_orbit, radial_profile=args.profile)
    if spec.self_gravity and spec.n_particles > 4096:
        raise ValueError('Self-gravitating disk calculations use Direct with at most 4096 disk particles. Reduce --particles.')
    cadence = args.orbits / 4.0 if args.save_every_orbits is None else args.save_every_orbits
    policy = DiskRunPolicy(total_inner_orbits=args.orbits,
        snapshot_every_orbits=cadence, diagnostic_every_orbits=cadence,
        acceleration_every_orbits=cadence, track_count=min(16, args.particles + 1),
        maximum_uncompressed_gib=args.max_output_gib)
    requested_steps = args.orbits / (1.0 / args.steps_per_orbit)
    if not math.isfinite(requested_steps):
        raise ValueError('The requested step count is too large. Reduce duration or steps-per-orbit.')
    steps = round(requested_steps)
    pair_steps = _check_work(args.particles + 1, steps, args)
    budget = estimate_disk_run_budget(spec, policy)
    if budget['estimated_uncompressed_gib'] > policy.maximum_uncompressed_gib:
        raise ValueError('Estimated uncompressed archive exceeds --max-output-gib. Reduce particles/output frequency or explicitly raise the limit.')
    plan = {'output': str(args.output), 'model': spec.metadata(), 'run_policy': asdict(policy),
            'integrator': 'leapfrog' if spec.self_gravity else 'whfast', 'gravity': 'basic direct summation',
            'integration_steps': steps, 'effective_inner_orbits': steps / args.steps_per_orbit,
            'save_interval_steps': max(1, round(cadence / (1.0 / args.steps_per_orbit))),
            'particle_pairs_times_steps': pair_steps, 'archive_budget': budget,
            'work_note': 'Exact energy diagnostics also use all particle pairs at saved diagnostic times.'}
    if not spec.self_gravity and spec.softening_au != 0:
        plan['orbit_check'] = 'For the supplied analytic circular-orbit verifier, select --softening-au 0.'
    return spec, policy, plan


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    disk = sub.add_parser('disk', help='Run a cold particle disk with REBOUND and save HDF5 snapshots.', formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    disk.add_argument('--output', type=Path, required=True, help='Fresh ASCII relative path for the run directory.')
    disk.add_argument('--particles', type=int, default=64, help='Disk particles; one star is added.')
    disk.add_argument('--orbits', type=float, default=0.2, help='Duration in inner-edge orbital periods.')
    disk.add_argument('--steps-per-orbit', type=int, default=80, help='Integration steps per inner-edge period; minimum 20.')
    disk.add_argument('--seed', type=int, default=42, help='Nonnegative random seed for initial conditions.')
    disk.add_argument('--self-gravity', action='store_true', help='Use massive disk particles with Direct/leapfrog; otherwise use massless tracers with WHFast.')
    disk.add_argument('--softening-au', type=float, default=0.05, help='Nonnegative Plummer softening in AU; choose zero for the analytic circular-orbit check.')
    disk.add_argument('--profile', choices=['power_law', 'tapered_similarity'], default='power_law', help='Initial radial surface-density family.')
    disk.add_argument('--save-every-orbits', type=float, help='Save states, forces and diagnostics at this inner-orbit spacing; default duration/4, rounded to steps.')
    disk.add_argument('--max-output-gib', type=float, default=0.1, help='Limit estimated uncompressed scientific-array size in GiB.')
    hernquist = sub.add_parser('hernquist', help='Use AGAMA equilibrium initial conditions and REBOUND evolution.', formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    hernquist.add_argument('--output', type=Path, required=True, help='Fresh ASCII relative run path.')
    hernquist.add_argument('--particles', type=int, default=128, help='Number of halo particles.')
    hernquist.add_argument('--seed', type=int, default=42, help='Nonnegative sampling seed.')
    hernquist.add_argument('--dt-myr', type=float, default=0.001, help='Finite positive timestep in Myr.')
    hernquist.add_argument('--duration-myr', type=float, default=0.01, help='Finite positive simulated duration in Myr, rounded to steps.')
    for command in (disk, hernquist):
        command.add_argument('--dry-run', action='store_true', help='Inspect settings, requested work and output path before starting.')
        command.add_argument('--max-steps', type=int, default=100000, help='Maximum scheduled integration steps.')
        command.add_argument('--max-pair-steps', type=int, default=10000000, help='Limit particle pairs multiplied by scheduled integration steps.')
    audit = sub.add_parser('audit', help='Read-only full integrity audit of a tiered v2 HDF5 archive.')
    audit.add_argument('archive', type=Path)
    args = parser.parse_args(argv)
    try:
        result = _execute(args)
    except (ValueError, OSError, ImportError, NotImplementedError, OverflowError, RuntimeError, KeyError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return 0


def _execute(args):
    if args.command == 'disk':
        from galaxy_lab.runner.protoplanetary_disk_pipeline import run_protoplanetary_disk
        output = _new_directory(args.output)
        spec, policy, plan = _disk_settings(args)
        if args.dry_run:
            return plan
        result = run_protoplanetary_disk(spec, policy, output)
    elif args.command == 'hernquist':
        from galaxy_lab.backends.agama_backend import AgamaBackend
        from galaxy_lab.models.specs import HernquistComponent, SimulationSpec
        from galaxy_lab.runner.pipeline import run_v1
        output = _new_directory(args.output)
        spec = SimulationSpec(components=(HernquistComponent('halo', 1e8, 1.0, args.particles),),
            dt_myr=args.dt_myr, duration_myr=args.duration_myr, softening_kpc=0.02,
            output_every_steps=1, seed=args.seed, gravity='direct')
        requested_steps = spec.duration_myr / spec.dt_myr
        if not math.isfinite(requested_steps):
            raise ValueError('The requested step count is too large. Reduce duration or increase dt-myr.')
        steps = round(requested_steps)
        pair_steps = _check_work(args.particles, steps, args)
        if args.dry_run:
            return {'output': str(output), 'spec': asdict(spec), 'integration_steps': steps,
                    'effective_duration_myr': steps * spec.dt_myr, 'snapshot_count': steps + 1,
                    'particle_pairs_times_steps': pair_steps, 'required_dependency': 'AGAMA',
                    'dependency_available': find_spec('agama') is not None}
        AgamaBackend()
        output.mkdir(parents=True, exist_ok=False)
        result = run_v1(spec, output)
        result['spec'] = asdict(spec)
        (output / 'manifest.json').write_text(json.dumps(result, indent=2) + '\n')
    else:
        from galaxy_lab.io.tiered_hdf5_audit import audit_tiered_hdf5_v2
        result = audit_tiered_hdf5_v2(args.archive, require_complete=True)
    return result


if __name__ == '__main__':
    raise SystemExit(main())
