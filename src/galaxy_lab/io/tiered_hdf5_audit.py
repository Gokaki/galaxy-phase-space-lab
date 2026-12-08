"""Independently audit tiered HDF5 v2 archives, read-only and with explicit integrity failures."""
from __future__ import annotations
import json
import multiprocessing
from pathlib import Path
from queue import Empty
import h5py
import numpy as np
from galaxy_lab.io.tiered_hdf5_v2 import SCHEMA_VERSION
ENERGY_DIAGNOSTIC_SCHEMA_V2 = 'galaxy-lab/energy-diagnostic-v2'

class ArchiveIntegrityError(RuntimeError):
    """Indicate invalid archive schema, shapes, timelines or numerical contents."""

def _audit_worker(result_queue: multiprocessing.Queue, path: str, require_complete: bool) -> None:
    """Run the direct audit in an isolated subprocess and return serializable results only."""
    try:
        result_queue.put(('PASS', audit_tiered_hdf5_v2(path, require_complete=require_complete)))
    except BaseException as exc:
        result_queue.put(('FAIL', f'{type(exc).__name__}: {exc}'))

def _require(condition: bool, message: str) -> None:
    """Fail immediately at the first unacceptable archive condition."""
    if not condition:
        raise ArchiveIntegrityError(message)

def _require_dataset(handle: h5py.File, path: str) -> h5py.Dataset:
    """Retrieve a required dataset and reject missing paths or incorrect object types."""
    _require(path in handle, f'Missing required path: {path}')
    value = handle[path]
    _require(isinstance(value, h5py.Dataset), f'Required path is not a dataset: {path}')
    return value

def _all_finite(dataset: h5py.Dataset, block_size: int=262144) -> bool:
    """Check finiteness in chunks along the first dimension without copying entire large tracks."""
    if dataset.size == 0:
        return True
    if dataset.ndim == 0:
        return bool(np.isfinite(dataset[()]))
    for start in range(0, dataset.shape[0], block_size):
        stop = min(dataset.shape[0], start + block_size)
        if not np.all(np.isfinite(dataset[start:stop])):
            return False
    return True

def _audit_axis(handle: h5py.File, group_path: str, payload_paths: tuple[str, ...], expected_tail_shapes: tuple[tuple[int, ...], ...], expected_dtypes: tuple[np.dtype, ...] | None=None) -> tuple[int, int]:
    """Audit an independent timeline and all its synchronized payloads."""
    step = _require_dataset(handle, f'{group_path}/step')
    time_internal = _require_dataset(handle, f'{group_path}/time_internal')
    _require(step.dtype == np.dtype('int64') and step.ndim == 1, f'{group_path}/step has an invalid dtype or dimension')
    _require(time_internal.dtype == np.dtype('float64') and time_internal.ndim == 1, f'{group_path}/time_internal has an invalid dtype or dimension')
    count = int(step.shape[0])
    _require(time_internal.shape == (count,), f'{group_path} has inconsistent step/time lengths')
    step_values = np.asarray(step)
    time_values = np.asarray(time_internal)
    _require(np.all(step_values >= 0), f'{group_path} contains negative step numbers')
    _require(_all_finite(time_internal) and np.all(time_values >= 0.0), f'{group_path} contains invalid times')
    if count > 1:
        _require(np.all(np.diff(step_values) > 0), f'{group_path} step numbers are not strictly increasing')
        _require(np.all(np.diff(time_values) > 0.0), f'{group_path} times are not strictly increasing')
    dtypes = tuple((np.dtype('float64') for _ in payload_paths)) if expected_dtypes is None else tuple((np.dtype(value) for value in expected_dtypes))
    _require(len(dtypes) == len(payload_paths), f'{group_path} has a dtype declaration count inconsistent with the payload')
    for payload_path, tail_shape, expected_dtype in zip(payload_paths, expected_tail_shapes, dtypes, strict=True):
        payload = _require_dataset(handle, payload_path)
        _require(payload.dtype == expected_dtype, f'{payload_path} must be {expected_dtype}')
        _require(payload.shape == (count, *tail_shape), f'{payload_path} shape disagrees with the timeline')
        _require(_all_finite(payload, block_size=1), f'{payload_path} contains NaN or Inf')
    return (count, int(step_values[-1]) if count else -1)

def audit_tiered_hdf5_v2(path: str | Path, require_complete: bool=False) -> dict[str, object]:
    """Audit a v2 archive; raise ArchiveIntegrityError on any corruption."""
    archive_path = Path(path)
    _require(archive_path.is_file(), f'Archive does not exist: {archive_path}')
    try:
        handle = h5py.File(archive_path, 'r', libver='latest', swmr=True)
    except OSError as exc:
        raise ArchiveIntegrityError(f'Not a readable HDF5 archive: {exc}') from exc
    try:
        required_attributes = {'schema_version', 'schema', 'n_particles', 'n_tracks', 'writer_complete', 'last_completed_step', 'full_snapshot_count', 'acceleration_snapshot_count', 'diagnostic_count', 'track_snapshot_count'}
        _require(required_attributes.issubset(handle.attrs.keys()), 'Missing required root attributes')
        _require(handle.attrs.get('schema_version') == SCHEMA_VERSION, 'schema_version mismatch')
        _require(handle.attrs.get('schema') == SCHEMA_VERSION, 'schema mismatch')
        particle_count = int(handle.attrs.get('n_particles', -1))
        track_count = int(handle.attrs.get('n_tracks', -1))
        _require(particle_count > 0, 'n_particles must be positive')
        _require(0 <= track_count <= particle_count, 'n_tracks is outside the valid range')
        writer_complete = bool(handle.attrs.get('writer_complete', False))
        if require_complete:
            _require(writer_complete, 'Archive was not marked complete by its writer')
        particle_id = _require_dataset(handle, 'particles/id')
        mass = _require_dataset(handle, 'particles/mass')
        component = _require_dataset(handle, 'particles/component')
        _require(particle_id.dtype == np.dtype('int64') and particle_id.shape == (particle_count,), 'Invalid particles/id schema')
        _require(mass.dtype == np.dtype('float64') and mass.shape == (particle_count,), 'Invalid particles/mass schema')
        _require(component.dtype == np.dtype('int32') and component.shape == (particle_count,), 'Invalid particles/component schema')
        ids = np.asarray(particle_id)
        components = np.asarray(component)
        _require(np.unique(ids).size == particle_count and np.all(ids >= 0), 'Particle IDs are repeated or negative')
        _require(_all_finite(mass) and np.all(np.asarray(mass) >= 0.0), 'Particle masses are nonfinite or negative')
        _require(np.all(components >= 0), 'Component IDs contain negative values')
        tracked_indices = _require_dataset(handle, 'tracks/particle_index')
        _require(tracked_indices.dtype == np.dtype('int64') and tracked_indices.shape == (track_count,), 'Invalid tracks/particle_index schema')
        tracked = np.asarray(tracked_indices)
        _require(np.unique(tracked).size == track_count, 'Tracked particle indices are repeated')
        _require(np.all((tracked >= 0) & (tracked < particle_count)), 'Tracked particle indices are out of bounds')
        full_count, full_last = _audit_axis(handle, 'snapshots/full', ('snapshots/full/position', 'snapshots/full/velocity'), ((particle_count, 3), (particle_count, 3)))
        acceleration_group = handle.get('snapshots/acceleration')
        _require(isinstance(acceleration_group, h5py.Group), 'Missing snapshots/acceleration group')
        acceleration_enabled = bool(acceleration_group.attrs.get('enabled', False))
        acceleration_payloads = ('snapshots/acceleration/value',) if acceleration_enabled else ()
        acceleration_shapes = ((particle_count, 3),) if acceleration_enabled else ()
        acceleration_count, acceleration_last = _audit_axis(handle, 'snapshots/acceleration', acceleration_payloads, acceleration_shapes)
        if not acceleration_enabled:
            _require(acceleration_count == 0, 'Acceleration records exist while acceleration saving is disabled')
        diagnostic_group = handle.get('diagnostics')
        _require(isinstance(diagnostic_group, h5py.Group), 'Missing diagnostics group')
        energy_v2_paths = ('diagnostics/potential_standard_error', 'diagnostics/sampled_pair_count', 'diagnostics/total_pair_count', 'diagnostics/energy_mode_code')
        energy_v2_presence = tuple((path in handle for path in energy_v2_paths))
        declared_energy_schema = str(diagnostic_group.attrs.get('energy_diagnostic_schema', 'legacy-unspecified'))
        uses_energy_v2 = declared_energy_schema == ENERGY_DIAGNOSTIC_SCHEMA_V2 or any(energy_v2_presence)
        if uses_energy_v2:
            _require(declared_energy_schema == ENERGY_DIAGNOSTIC_SCHEMA_V2, 'Energy V2 datasets exist without the correct energy_diagnostic_schema')
            _require(all(energy_v2_presence), 'Energy diagnostic V2 provenance fields are incomplete')
            diagnostic_payloads = ('diagnostics/kinetic_energy', 'diagnostics/potential_energy', 'diagnostics/total_energy', *energy_v2_paths, 'diagnostics/angular_momentum', 'diagnostics/center_of_mass')
            diagnostic_shapes = ((), (), (), (), (), (), (), (3,), (3,))
            diagnostic_dtypes = (np.dtype('float64'), np.dtype('float64'), np.dtype('float64'), np.dtype('float64'), np.dtype('int64'), np.dtype('int64'), np.dtype('int8'), np.dtype('float64'), np.dtype('float64'))
            audited_energy_schema = ENERGY_DIAGNOSTIC_SCHEMA_V2
        else:
            _require(declared_energy_schema == 'legacy-unspecified', f'Unknown energy_diagnostic_schema: {declared_energy_schema}')
            diagnostic_payloads = ('diagnostics/kinetic_energy', 'diagnostics/potential_energy', 'diagnostics/total_energy', 'diagnostics/angular_momentum', 'diagnostics/center_of_mass')
            diagnostic_shapes = ((), (), (), (3,), (3,))
            diagnostic_dtypes = None
            audited_energy_schema = 'legacy-unspecified'
        diagnostic_count, diagnostic_last = _audit_axis(handle, 'diagnostics', diagnostic_payloads, diagnostic_shapes, diagnostic_dtypes)
        if audited_energy_schema == ENERGY_DIAGNOSTIC_SCHEMA_V2:
            expected_mode_mapping = {'0': 'unspecified', '1': 'exact', '2': 'fixed_pair_monte_carlo'}
            try:
                mode_mapping = json.loads(str(diagnostic_group.attrs.get('energy_mode_code_json', '')))
            except json.JSONDecodeError as exc:
                raise ArchiveIntegrityError(f'energy_mode_code_json is not valid JSON: {exc}') from exc
            _require(mode_mapping == expected_mode_mapping, 'energy_mode_code_json disagrees with the V2 convention')
            standard_error = np.asarray(handle['diagnostics/potential_standard_error'], dtype=np.float64)
            sampled_pair_count = np.asarray(handle['diagnostics/sampled_pair_count'], dtype=np.int64)
            total_pair_count = np.asarray(handle['diagnostics/total_pair_count'], dtype=np.int64)
            energy_mode_code = np.asarray(handle['diagnostics/energy_mode_code'], dtype=np.int8)
            expected_total_pairs = particle_count * (particle_count - 1) // 2
            _require(np.all(standard_error >= 0.0), 'potential_standard_error contains negative values')
            _require(np.all((sampled_pair_count >= 0) & (sampled_pair_count <= total_pair_count)), 'sampled_pair_count is outside the valid range')
            _require(np.all(np.isin(energy_mode_code, (0, 1, 2))), 'energy_mode_code contains unknown values')
            _require(np.all((energy_mode_code == 0) | (total_pair_count == expected_total_pairs)), 'Declared estimation mode has total_pair_count inconsistent with N(N-1)/2')
            _require(np.all((energy_mode_code != 1) | (sampled_pair_count == total_pair_count) & (total_pair_count > 0)), 'Inconsistent pair counts for exact mode')
            _require(np.all((energy_mode_code != 2) | (sampled_pair_count > 0) & (sampled_pair_count < total_pair_count)), 'Inconsistent pair counts for Monte Carlo mode')
            _require(np.all((energy_mode_code != 0) | (sampled_pair_count == 0) & (total_pair_count == 0) & (standard_error == 0.0)), 'Unspecified mode must not fabricate pair provenance or standard error')
        track_snapshot_count, track_last = _audit_axis(handle, 'tracks', ('tracks/position', 'tracks/velocity'), ((track_count, 3), (track_count, 3)))
        expected_counts = {'full_snapshot_count': full_count, 'acceleration_snapshot_count': acceleration_count, 'diagnostic_count': diagnostic_count, 'track_snapshot_count': track_snapshot_count}
        for attribute, expected in expected_counts.items():
            _require(int(handle.attrs.get(attribute, -1)) == expected, f'Root attribute {attribute} disagrees with the dataset length')
        expected_last = max(full_last, acceleration_last, diagnostic_last, track_last)
        _require(int(handle.attrs.get('last_completed_step', -2)) == expected_last, 'last_completed_step disagrees with the actual timelines')
        return {'status': 'PASS', 'path': str(archive_path), 'schema': SCHEMA_VERSION, 'writer_complete': writer_complete, 'particle_count': particle_count, 'track_count': track_count, 'counts': expected_counts, 'last_completed_step': expected_last, 'energy_diagnostic_schema': audited_energy_schema, 'energy_provenance_available': audited_energy_schema == ENERGY_DIAGNOSTIC_SCHEMA_V2}
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        raise ArchiveIntegrityError(f'Uninterpretable archive structure or attributes: {exc}') from exc
    finally:
        handle.close()

def audit_tiered_hdf5_v2_isolated(path: str | Path, require_complete: bool=False, timeout_seconds: float=5.0) -> dict[str, object]:
    """Audit in a subprocess with a hard timeout so blocked HDF5 reads do not block the parent."""
    if not np.isfinite(timeout_seconds) or timeout_seconds <= 0.0:
        raise ValueError('timeout_seconds must be finite and positive.')
    context = multiprocessing.get_context('spawn')
    result_queue = context.Queue(maxsize=1)
    process = context.Process(target=_audit_worker, args=(result_queue, str(Path(path)), bool(require_complete)), daemon=True)
    process.start()
    process.join(float(timeout_seconds))
    if process.is_alive():
        process.terminate()
        process.join(1.0)
        if process.is_alive():
            process.kill()
            process.join(1.0)
        result_queue.close()
        raise ArchiveIntegrityError(f'Archive audit exceeded the hard timeout of {timeout_seconds:.3f} seconds; the isolated process was terminated')
    try:
        status, payload = result_queue.get(timeout=1.0)
    except Empty as exc:
        raise ArchiveIntegrityError(f'Isolated audit process returned no result; exit code={process.exitcode}') from exc
    finally:
        result_queue.close()
    if status != 'PASS':
        raise ArchiveIntegrityError(str(payload))
    return payload
