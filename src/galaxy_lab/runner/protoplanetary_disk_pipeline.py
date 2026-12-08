"""Production disk orchestration: budget, long-term integration, HDF5 v2, diagnostics and REBOUND checkpoint."""
from __future__ import annotations
from dataclasses import asdict, dataclass
import json
import math
from numbers import Integral
from pathlib import Path
import shutil
import time
import numpy as np
import rebound
from galaxy_lab.backends.rebound_disk import ReboundDiskBackend
from galaxy_lab.io.tiered_hdf5_audit import audit_tiered_hdf5_v2
from galaxy_lab.io.tiered_hdf5_v2 import TieredHDF5WriterV2, TieredStoragePolicyV2
from galaxy_lab.models.protoplanetary_disk import ProtoplanetaryDiskSpec, sample_cold_keplerian_disk

@dataclass(frozen=True)
class DiskRunPolicy:
    """Specify simulation duration, output cadences and local archive budget."""
    total_inner_orbits: float = 100.0
    snapshot_every_orbits: float = 1.0
    diagnostic_every_orbits: float = 0.25
    acceleration_every_orbits: float = 5.0
    track_count: int = 64
    maximum_uncompressed_gib: float = 8.0

    def __post_init__(self) -> None:
        """Reject nonfinite cadences, nongenuine integer track counts and invalid disk limits."""
        for name, value in (('total_inner_orbits', self.total_inner_orbits), ('snapshot_every_orbits', self.snapshot_every_orbits), ('diagnostic_every_orbits', self.diagnostic_every_orbits), ('acceleration_every_orbits', self.acceleration_every_orbits), ('maximum_uncompressed_gib', self.maximum_uncompressed_gib)):
            if not math.isfinite(float(value)) or float(value) <= 0.0:
                raise ValueError(f'{name} must be finite and positive.')
        if isinstance(self.track_count, (bool, np.bool_)) or not isinstance(self.track_count, Integral) or int(self.track_count) < 0:
            raise ValueError('track_count must be a nonnegative integer.')
        if float(self.snapshot_every_orbits) > float(self.total_inner_orbits):
            raise ValueError('At least an initial and a final full snapshot must be saved.')

def _schedule(total_orbits: float, every_orbits: float, dt_orbits: float) -> np.ndarray:
    """Quantize physical output cadences to integer integration steps, including zero and the endpoint."""
    total_steps = int(round(float(total_orbits) / float(dt_orbits)))
    interval_steps = max(1, int(round(float(every_orbits) / float(dt_orbits))))
    steps = np.arange(0, total_steps + 1, interval_steps, dtype=np.int64)
    if steps[-1] != total_steps:
        steps = np.append(steps, total_steps)
    return np.unique(steps)

def estimate_disk_run_budget(spec: ProtoplanetaryDiskSpec, policy: DiskRunPolicy) -> dict[str, float | int]:
    """Conservatively estimate uncompressed output size and record counts before execution."""
    dt_orbits = 1.0 / int(spec.steps_per_inner_orbit)
    full_steps = _schedule(policy.total_inner_orbits, policy.snapshot_every_orbits, dt_orbits)
    diagnostic_steps = _schedule(policy.total_inner_orbits, policy.diagnostic_every_orbits, dt_orbits)
    acceleration_steps = _schedule(policy.total_inner_orbits, policy.acceleration_every_orbits, dt_orbits)
    particle_count = int(spec.n_particles) + 1
    track_count = min(int(policy.track_count), particle_count)
    full_bytes = len(full_steps) * particle_count * 3 * 8 * 2
    acceleration_bytes = len(acceleration_steps) * particle_count * 3 * 8
    track_bytes = len(diagnostic_steps) * track_count * 3 * 8 * 2
    diagnostic_bytes = len(diagnostic_steps) * 113
    static_bytes = particle_count * (8 + 8 + 4)
    total_bytes = int(full_bytes + acceleration_bytes + track_bytes + diagnostic_bytes + static_bytes)
    return {'particle_count': particle_count, 'full_snapshot_count': int(len(full_steps)), 'diagnostic_count': int(len(diagnostic_steps)), 'acceleration_snapshot_count': int(len(acceleration_steps)), 'track_count': track_count, 'estimated_uncompressed_bytes': total_bytes, 'estimated_uncompressed_gib': total_bytes / 1024.0 ** 3}

def _tracked_indices(particle_count: int, track_count: int) -> np.ndarray:
    """Track the star and uniformly spaced disk indices deterministically across runs."""
    if track_count <= 0:
        return np.empty(0, dtype=np.int64)
    if track_count >= particle_count:
        return np.arange(particle_count, dtype=np.int64)
    disk_slots = max(0, track_count - 1)
    if disk_slots == 0:
        return np.array([0], dtype=np.int64)
    disk_indices = np.linspace(1, particle_count - 1, disk_slots, dtype=np.int64)
    return np.unique(np.concatenate((np.array([0], dtype=np.int64), disk_indices)))

def run_protoplanetary_disk(spec: ProtoplanetaryDiskSpec, policy: DiskRunPolicy, run_directory: str | Path) -> dict[str, object]:
    """Run a disk simulation in a fresh directory and write scientific data, checkpoint and manifest."""
    run_dir = Path(run_directory)
    if run_dir.exists():
        raise FileExistsError(f'Run directory already exists; overwriting is refused: {run_dir}')
    budget = estimate_disk_run_budget(spec, policy)
    if float(budget['estimated_uncompressed_gib']) > float(policy.maximum_uncompressed_gib):
        raise ValueError('Conservative uncompressed archive budget exceeds the user limit.')
    run_dir.parent.mkdir(parents=True, exist_ok=True)
    available_bytes = shutil.disk_usage(run_dir.parent).free
    if int(budget['estimated_uncompressed_bytes']) * 2 > available_bytes:
        raise OSError('Insufficient free disk space for the archive and safety margin.')
    run_dir.mkdir(parents=True, exist_ok=False)
    science_path = run_dir / 'science_v2.h5'
    checkpoint_path = run_dir / 'rebound_checkpoint.bin'
    manifest_path = run_dir / 'manifest.json'
    state = sample_cold_keplerian_disk(spec)
    backend = ReboundDiskBackend().initialize(state, spec)
    particle_count = len(state.mass)
    total_pair_count = particle_count * (particle_count - 1) // 2
    tracked = _tracked_indices(particle_count, int(policy.track_count))
    dt_orbits = 1.0 / int(spec.steps_per_inner_orbit)
    full_steps = set(_schedule(policy.total_inner_orbits, policy.snapshot_every_orbits, dt_orbits).tolist())
    diagnostic_steps = set(_schedule(policy.total_inner_orbits, policy.diagnostic_every_orbits, dt_orbits).tolist())
    acceleration_steps = set(_schedule(policy.total_inner_orbits, policy.acceleration_every_orbits, dt_orbits).tolist())
    all_steps = sorted(full_steps | diagnostic_steps | acceleration_steps)
    storage_policy = TieredStoragePolicyV2(full_snapshot_every_steps=max(1, int(round(policy.snapshot_every_orbits / dt_orbits))), diagnostic_every_steps=max(1, int(round(policy.diagnostic_every_orbits / dt_orbits))), track_every_steps=max(1, int(round(policy.diagnostic_every_orbits / dt_orbits))), save_acceleration=True, acceleration_every_steps=max(1, int(round(policy.acceleration_every_orbits / dt_orbits))))
    metadata = {'model_family': 'protoplanetary_disk', 'spec_json': json.dumps(spec.metadata(), ensure_ascii=False, sort_keys=True), 'run_policy_json': json.dumps(asdict(policy), ensure_ascii=False, sort_keys=True), 'budget_json': json.dumps(budget, ensure_ascii=False, sort_keys=True), 'rebound_version': str(rebound.__version__), 'canonical_length_unit': 'kpc', 'canonical_mass_unit': 'Msun', 'canonical_velocity_unit': 'km/s', 'canonical_time_unit': 'kpc/(km/s)'}
    started = time.perf_counter()
    try:
        with TieredHDF5WriterV2(science_path, particle_ids=state.particle_id, masses=state.mass, components=state.component_id, tracked_indices=tracked, policy=storage_policy, metadata=metadata, enable_swmr=True) as writer:
            for integration_step in all_steps:
                orbit_target = integration_step * dt_orbits
                backend.integrate_inner_orbits(orbit_target)
                current = backend.snapshot()
                time_internal = float(backend.sim.t)
                if integration_step in full_steps:
                    writer.append_full_snapshot(integration_step, time_internal, current.position, current.velocity)
                if integration_step in acceleration_steps:
                    writer.append_acceleration(integration_step, time_internal, backend.accelerations())
                if integration_step in diagnostic_steps:
                    kinetic, potential, _ = backend.energy_components()
                    writer.append_diagnostics(integration_step, time_internal, kinetic, potential, backend.total_angular_momentum(), backend.center_of_mass(), potential_standard_error=0.0, sampled_pair_count=total_pair_count, total_pair_count=total_pair_count, energy_mode='exact')
                    writer.append_tracks(integration_step, time_internal, current.position[tracked], current.velocity[tracked])
        backend.checkpoint(checkpoint_path)
        audit = audit_tiered_hdf5_v2(science_path, require_complete=True)
        elapsed_seconds = time.perf_counter() - started
        manifest = {'status': 'PASS', 'model_family': 'protoplanetary_disk', 'spec': spec.metadata(), 'run_policy': asdict(policy), 'budget': budget, 'elapsed_seconds': elapsed_seconds, 'science_hdf5': str(science_path), 'checkpoint': str(checkpoint_path), 'hdf5_audit': audit, 'energy_diagnostic': {'mode': 'exact', 'potential_standard_error': 0.0, 'sampled_pair_count': total_pair_count, 'total_pair_count': total_pair_count}}
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
        return manifest
    except Exception as exc:
        failure = {'status': 'FAIL', 'error_type': type(exc).__name__, 'error': str(exc), 'spec': spec.metadata(), 'run_policy': asdict(policy), 'budget': budget}
        manifest_path.write_text(json.dumps(failure, ensure_ascii=False, indent=2), encoding='utf-8')
        raise
