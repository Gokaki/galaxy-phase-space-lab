"""Tiered HDF5 v2 decouples full phase-space snapshots from costly forced acceleration refreshes."""
from __future__ import annotations
from dataclasses import dataclass
import json
import math
from numbers import Integral, Real
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence
import h5py
import numpy as np
SCHEMA_VERSION = 'galaxy-lab/tiered-hdf5-v2'
COMMITTED_DELTA_SCHEMA_VERSION = 'galaxy-lab/tiered-hdf5-committed-delta-v1'

@dataclass(frozen=True)
class TieredStoragePolicyV2:
    """Specify separate output cadences for scientific quantities without repeating whole-galaxy snapshots for diagnostics."""
    full_snapshot_every_steps: int = 10
    diagnostic_every_steps: int = 1
    track_every_steps: int = 1
    save_acceleration: bool = True
    acceleration_every_steps: int = 50

    def __post_init__(self) -> None:
        """Reject invalid or infeasible output policies before a long computation begins."""
        positive_values = (self.full_snapshot_every_steps, self.diagnostic_every_steps, self.track_every_steps, self.acceleration_every_steps)
        if any((isinstance(value, (bool, np.bool_)) or not isinstance(value, Integral) or int(value) <= 0 for value in positive_values)):
            raise ValueError('All saving intervals must be genuine positive integers.')
        if not isinstance(self.save_acceleration, (bool, np.bool_)):
            raise ValueError('save_acceleration must be boolean.')

class TieredHDF5WriterV2:
    """Write a simulation using extensible, flushable datasets with independent timelines."""

    def __init__(self, path: str | Path, particle_ids: np.ndarray, masses: np.ndarray, components: np.ndarray, tracked_indices: np.ndarray, policy: TieredStoragePolicyV2, metadata: Mapping[str, str | int | float | bool] | None=None, enable_swmr: bool=True) -> None:
        """Create all SWMR objects up front; subsequent writes append only along the time dimension."""
        source_particle_ids = np.asarray(particle_ids)
        source_masses = np.asarray(masses)
        source_components = np.asarray(components)
        source_tracked_indices = np.asarray(tracked_indices)
        self._require_integer_source(source_particle_ids, 'particle_ids')
        self._require_integer_source(source_components, 'components')
        self._require_integer_source(source_tracked_indices, 'tracked_indices')
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.policy = policy
        self.particle_ids = np.array(source_particle_ids, dtype=np.int64, order='C', copy=True)
        self.masses = np.array(source_masses, dtype=np.float64, order='C', copy=True)
        self.components = np.array(source_components, dtype=np.int32, order='C', copy=True)
        self.tracked_indices = np.array(source_tracked_indices, dtype=np.int64, order='C', copy=True)
        self._validate_static_arrays()
        self.particle_count = int(self.particle_ids.size)
        self.track_count = int(self.tracked_indices.size)
        self._stream_coordinates: dict[str, tuple[int, float] | None] = {'full': None, 'acceleration': None, 'diagnostics': None, 'tracks': None}
        self.file: h5py.File | None = None
        try:
            self.file = h5py.File(self.path, 'w', libver='latest')
            self._create_layout(metadata or {})
            self.file.flush()
            if enable_swmr:
                self.file.swmr_mode = True
        except Exception:
            if self.file is not None and self.file.id.valid:
                self.file.close()
            raise

    @classmethod
    def resume_existing(cls, path: str | Path, particle_ids: np.ndarray, masses: np.ndarray, components: np.ndarray, tracked_indices: np.ndarray, policy: TieredStoragePolicyV2, committed_lengths: Mapping[str, int], expected_metadata: Mapping[str, str | int | float | bool] | None=None, enable_swmr: bool=True) -> 'TieredHDF5WriterV2':
        """Truncate uncommitted tails at the external joint commit point and restore four independent append timelines."""
        writer = cls.__new__(cls)
        source_particle_ids = np.asarray(particle_ids)
        source_components = np.asarray(components)
        source_tracked_indices = np.asarray(tracked_indices)
        writer._require_integer_source(source_particle_ids, 'particle_ids')
        writer._require_integer_source(source_components, 'components')
        writer._require_integer_source(source_tracked_indices, 'tracked_indices')
        writer.path = Path(path)
        writer.policy = policy
        writer.particle_ids = np.array(source_particle_ids, dtype=np.int64, order='C', copy=True)
        writer.masses = np.array(masses, dtype=np.float64, order='C', copy=True)
        writer.components = np.array(source_components, dtype=np.int32, order='C', copy=True)
        writer.tracked_indices = np.array(source_tracked_indices, dtype=np.int64, order='C', copy=True)
        writer._validate_static_arrays()
        writer.particle_count = int(writer.particle_ids.size)
        writer.track_count = int(writer.tracked_indices.size)
        writer._stream_coordinates = {'full': None, 'acceleration': None, 'diagnostics': None, 'tracks': None}
        writer.resume_observed_lengths: dict[str, int] = {}
        writer.file = None
        required_streams = {'full', 'acceleration', 'diagnostics', 'tracks'}
        if set(committed_lengths) != required_streams:
            raise ValueError('committed_lengths must contain exactly full, acceleration, diagnostics and tracks.')
        normalized_lengths: dict[str, int] = {}
        for stream in sorted(required_streams):
            value = committed_lengths[stream]
            if isinstance(value, (bool, np.bool_)) or not isinstance(value, Integral) or int(value) < 0:
                raise ValueError(f'{stream} committed length must be a nonnegative integer.')
            normalized_lengths[stream] = int(value)
        try:
            writer.file = h5py.File(writer.path, 'r+', libver='latest')
            if str(writer.file.attrs.get('schema_version', '')) != SCHEMA_VERSION:
                raise RuntimeError('HDF5 schema_version disagrees with tiered-hdf5-v2.')
            if bool(writer.file.attrs.get('writer_complete', False)):
                raise RuntimeError('A completed HDF5 archive cannot enter recovery/resume mode.')
            if int(writer.file.attrs.get('n_particles', -1)) != writer.particle_count:
                raise RuntimeError('HDF5 particle count disagrees with the recovery request.')
            if int(writer.file.attrs.get('n_tracks', -1)) != writer.track_count:
                raise RuntimeError('HDF5 tracked particle count disagrees with the recovery request.')
            if not np.array_equal(writer.file['particles/id'][:], writer.particle_ids):
                raise RuntimeError('HDF5 particle ID table disagrees with the recovery request.')
            if not np.array_equal(writer.file['particles/mass'][:], writer.masses):
                raise RuntimeError('HDF5 mass table disagrees with the recovery request.')
            if not np.array_equal(writer.file['particles/component'][:], writer.components):
                raise RuntimeError('HDF5 component table disagrees with the recovery request.')
            if not np.array_equal(writer.file['tracks/particle_index'][:], writer.tracked_indices):
                raise RuntimeError('HDF5 tracked indices disagree with the recovery request.')
            if bool(writer.file['snapshots/acceleration'].attrs.get('enabled', False)) != bool(policy.save_acceleration):
                raise RuntimeError('HDF5 acceleration policy disagrees with the recovery request.')
            for key, expected in (expected_metadata or {}).items():
                if str(key) not in writer.file.attrs:
                    raise RuntimeError(f'HDF5 is missing immutable recovery attribute {key}。')
                observed = writer.file.attrs[str(key)]
                if isinstance(expected, str):
                    matched = str(observed) == expected
                elif isinstance(expected, (bool, np.bool_)):
                    matched = bool(observed) == bool(expected)
                elif isinstance(expected, Integral):
                    matched = int(observed) == int(expected)
                else:
                    matched = np.float64(observed).tobytes() == np.float64(expected).tobytes()
                if not matched:
                    raise RuntimeError(f'HDF5 metadata mismatch for {key}: observed={observed!r}, expected={expected!r}')
            writer.full_step = writer.file['snapshots/full/step']
            writer.full_time = writer.file['snapshots/full/time_internal']
            writer.full_position = writer.file['snapshots/full/position']
            writer.full_velocity = writer.file['snapshots/full/velocity']
            writer.acceleration_step = writer.file['snapshots/acceleration/step']
            writer.acceleration_time = writer.file['snapshots/acceleration/time_internal']
            writer.acceleration_value = writer.file['snapshots/acceleration/value'] if policy.save_acceleration else None
            writer.diagnostic_step = writer.file['diagnostics/step']
            writer.diagnostic_time = writer.file['diagnostics/time_internal']
            writer.kinetic = writer.file['diagnostics/kinetic_energy']
            writer.potential = writer.file['diagnostics/potential_energy']
            writer.total_energy = writer.file['diagnostics/total_energy']
            writer.potential_standard_error = writer.file['diagnostics/potential_standard_error']
            writer.sampled_pair_count = writer.file['diagnostics/sampled_pair_count']
            writer.total_pair_count = writer.file['diagnostics/total_pair_count']
            writer.energy_mode_code = writer.file['diagnostics/energy_mode_code']
            writer.angular_momentum = writer.file['diagnostics/angular_momentum']
            writer.center_of_mass = writer.file['diagnostics/center_of_mass']
            writer.track_step = writer.file['tracks/step']
            writer.track_time = writer.file['tracks/time_internal']
            writer.track_position = writer.file['tracks/position']
            writer.track_velocity = writer.file['tracks/velocity']
            stream_datasets: dict[str, tuple[h5py.Dataset, ...]] = {'full': (writer.full_step, writer.full_time, writer.full_position, writer.full_velocity), 'acceleration': tuple((dataset for dataset in (writer.acceleration_step, writer.acceleration_time, writer.acceleration_value) if dataset is not None)), 'diagnostics': (writer.diagnostic_step, writer.diagnostic_time, writer.kinetic, writer.potential, writer.total_energy, writer.potential_standard_error, writer.sampled_pair_count, writer.total_pair_count, writer.energy_mode_code, writer.angular_momentum, writer.center_of_mass), 'tracks': (writer.track_step, writer.track_time, writer.track_position, writer.track_velocity)}
            for stream, datasets in stream_datasets.items():
                writer.resume_observed_lengths[stream] = int(datasets[0].shape[0])
                committed = normalized_lengths[stream]
                if any((int(dataset.shape[0]) < committed for dataset in datasets)):
                    raise RuntimeError(f'{stream} dataset is shorter than the jointly committed prefix declared by the recovery pointer.')
                for dataset in datasets:
                    dataset.resize(committed, axis=0)
            stream_axes = {'full': (writer.full_step, writer.full_time), 'acceleration': (writer.acceleration_step, writer.acceleration_time), 'diagnostics': (writer.diagnostic_step, writer.diagnostic_time), 'tracks': (writer.track_step, writer.track_time)}
            for stream, (step_axis, time_axis) in stream_axes.items():
                if int(step_axis.shape[0]) == 0:
                    writer._stream_coordinates[stream] = None
                else:
                    writer._stream_coordinates[stream] = (int(step_axis[-1]), float(time_axis[-1]))
            writer.file.attrs.modify('writer_complete', False)
            remaining_steps = [coordinate[0] for coordinate in writer._stream_coordinates.values() if coordinate is not None]
            writer.file.attrs.modify('last_completed_step', max(remaining_steps) if remaining_steps else -1)
            writer._update_counts()
            writer.file.flush()
            if enable_swmr:
                writer.file.swmr_mode = True
            return writer
        except Exception:
            if writer.file is not None and writer.file.id.valid:
                writer.file.close()
            raise

    @classmethod
    def rebuild_committed_prefix_from_swmr(cls, source_path: str | Path, destination_path: str | Path, particle_ids: np.ndarray, masses: np.ndarray, components: np.ndarray, tracked_indices: np.ndarray, policy: TieredStoragePolicyV2, committed_lengths: Mapping[str, int], metadata: Mapping[str, str | int | float | bool], expected_metadata: Mapping[str, str | int | float | bool], committed_step: int, generation_name: str, progress_callback: Callable[[dict[str, Any]], None] | None=None) -> dict[str, object]:
        """Read the incident SWMR file and copy the authoritative jointly committed prefix into a new clean archive in chunks."""
        source = Path(source_path)
        destination = Path(destination_path)
        if not source.is_file():
            raise FileNotFoundError(f'Incident HDF5 file does not exist: {source}')
        if destination.exists():
            raise FileExistsError(f'Salvage target already exists: {destination}')
        required_streams = {'full', 'acceleration', 'diagnostics', 'tracks'}
        if set(committed_lengths) != required_streams:
            raise ValueError('committed_lengths must contain exactly the four streams.')
        normalized_lengths: dict[str, int] = {}
        for stream in sorted(required_streams):
            value = committed_lengths[stream]
            if isinstance(value, (bool, np.bool_)) or not isinstance(value, Integral) or int(value) < 0:
                raise ValueError(f'{stream} committed length must be a nonnegative integer.')
            normalized_lengths[stream] = int(value)
        normalized_particle_ids = np.asarray(particle_ids, dtype=np.int64)
        normalized_masses = np.asarray(masses, dtype=np.float64)
        normalized_components = np.asarray(components, dtype=np.int32)
        normalized_tracked_indices = np.asarray(tracked_indices, dtype=np.int64)
        stream_paths: dict[str, tuple[str, ...]] = {'full': ('snapshots/full/step', 'snapshots/full/time_internal', 'snapshots/full/position', 'snapshots/full/velocity'), 'acceleration': ('snapshots/acceleration/step', 'snapshots/acceleration/time_internal') + (('snapshots/acceleration/value',) if policy.save_acceleration else ()), 'diagnostics': ('diagnostics/step', 'diagnostics/time_internal', 'diagnostics/kinetic_energy', 'diagnostics/potential_energy', 'diagnostics/total_energy', 'diagnostics/potential_standard_error', 'diagnostics/sampled_pair_count', 'diagnostics/total_pair_count', 'diagnostics/energy_mode_code', 'diagnostics/angular_momentum', 'diagnostics/center_of_mass'), 'tracks': ('tracks/step', 'tracks/time_internal', 'tracks/position', 'tracks/velocity')}
        rebuilt: TieredHDF5WriterV2 | None = None
        observed_lengths: dict[str, int] = {}
        copied_dataset_count = 0
        copied_logical_bytes = 0
        try:
            with h5py.File(source, 'r', libver='latest', swmr=True) as crashed:
                if str(crashed.attrs.get('schema_version', '')) != SCHEMA_VERSION:
                    raise RuntimeError('Incident HDF5 schema_version is incompatible.')
                if bool(crashed.attrs.get('writer_complete', False)):
                    raise RuntimeError('Incident HDF5 is marked complete; salvage/resume is refused.')
                if int(crashed.attrs.get('n_particles', -1)) != int(normalized_particle_ids.size):
                    raise RuntimeError('Incident HDF5 particle count disagrees with the recovery request.')
                if int(crashed.attrs.get('n_tracks', -1)) != int(normalized_tracked_indices.size):
                    raise RuntimeError('Incident HDF5 tracked particle count disagrees with the recovery request.')
                if not np.array_equal(crashed['particles/id'][:], normalized_particle_ids):
                    raise RuntimeError('Incident HDF5 particle ID table disagrees with the recovery request.')
                if not np.array_equal(crashed['particles/mass'][:], normalized_masses):
                    raise RuntimeError('Incident HDF5 mass table disagrees with the recovery request.')
                if not np.array_equal(crashed['particles/component'][:], normalized_components):
                    raise RuntimeError('Incident HDF5 component table disagrees with the recovery request.')
                if not np.array_equal(crashed['tracks/particle_index'][:], normalized_tracked_indices):
                    raise RuntimeError('Incident HDF5 tracked indices disagree with the recovery request.')
                if bool(crashed['snapshots/acceleration'].attrs.get('enabled', False)) != bool(policy.save_acceleration):
                    raise RuntimeError('Incident HDF5 acceleration policy disagrees with the recovery request.')
                for key, expected in expected_metadata.items():
                    if str(key) not in crashed.attrs:
                        raise RuntimeError(f'Incident HDF5 is missing immutable attribute {key}。')
                    observed = crashed.attrs[str(key)]
                    if isinstance(expected, str):
                        matched = str(observed) == expected
                    elif isinstance(expected, (bool, np.bool_)):
                        matched = bool(observed) == bool(expected)
                    elif isinstance(expected, Integral):
                        matched = int(observed) == int(expected)
                    else:
                        matched = np.float64(observed).tobytes() == np.float64(expected).tobytes()
                    if not matched:
                        raise RuntimeError(f'Incident HDF5 metadata mismatch for {key}: observed={observed!r}, expected={expected!r}')
                for stream, paths in stream_paths.items():
                    for dataset_path in paths:
                        crashed[dataset_path].refresh()
                    observed_lengths[stream] = int(crashed[paths[0]].shape[0])
                    committed = normalized_lengths[stream]
                    if any((int(crashed[dataset_path].shape[0]) < committed for dataset_path in paths)):
                        raise RuntimeError(f'Incident HDF5 stream {stream} is shorter than the authoritative jointly committed prefix.')
                    if committed > 0:
                        steps = np.asarray(crashed[paths[0]][:committed], dtype=np.int64)
                        times = np.asarray(crashed[paths[1]][:committed], dtype=np.float64)
                        if np.any(np.diff(steps) <= 0) or np.any(~np.isfinite(times)) or np.any(np.diff(times) <= 0):
                            raise RuntimeError(f'Incident HDF5 stream {stream} safe-prefix timeline is not strictly increasing.')
                if progress_callback is not None:
                    progress_callback({'stage': 'source_validated', 'observed_lengths': observed_lengths, 'committed_lengths': normalized_lengths})
                rebuilt = cls(destination, particle_ids=normalized_particle_ids, masses=normalized_masses, components=normalized_components, tracked_indices=normalized_tracked_indices, policy=policy, metadata=metadata, enable_swmr=False)
                destination_datasets: dict[str, tuple[h5py.Dataset, ...]] = {'full': (rebuilt.full_step, rebuilt.full_time, rebuilt.full_position, rebuilt.full_velocity), 'acceleration': tuple((dataset for dataset in (rebuilt.acceleration_step, rebuilt.acceleration_time, rebuilt.acceleration_value) if dataset is not None)), 'diagnostics': (rebuilt.diagnostic_step, rebuilt.diagnostic_time, rebuilt.kinetic, rebuilt.potential, rebuilt.total_energy, rebuilt.potential_standard_error, rebuilt.sampled_pair_count, rebuilt.total_pair_count, rebuilt.energy_mode_code, rebuilt.angular_momentum, rebuilt.center_of_mass), 'tracks': (rebuilt.track_step, rebuilt.track_time, rebuilt.track_position, rebuilt.track_velocity)}
                for stream, paths in stream_paths.items():
                    targets = destination_datasets[stream]
                    if len(paths) != len(targets):
                        raise RuntimeError(f'{stream} has inconsistent source/target dataset counts.')
                    committed = normalized_lengths[stream]
                    for dataset_path, target in zip(paths, targets):
                        source_dataset = crashed[dataset_path]
                        if tuple(source_dataset.shape[1:]) != tuple(target.shape[1:]):
                            raise RuntimeError(f'{dataset_path} has non-time dimensions inconsistent with the new archive.')
                        if source_dataset.dtype != target.dtype:
                            raise RuntimeError(f'{dataset_path} has a dtype inconsistent with the new archive.')
                        target.resize(committed, axis=0)
                        bytes_per_record = int(np.prod(source_dataset.shape[1:], dtype=np.int64) if source_dataset.ndim > 1 else 1) * int(source_dataset.dtype.itemsize)
                        batch_size = max(1, min(256, 32 * 1024 * 1024 // max(1, bytes_per_record)))
                        for start in range(0, committed, batch_size):
                            stop = min(committed, start + batch_size)
                            target[start:stop] = source_dataset[start:stop]
                            if progress_callback is not None:
                                progress_callback({'stage': 'copy_batch', 'stream': stream, 'dataset_path': dataset_path, 'copied_records': int(stop), 'committed_records': int(committed)})
                        copied_dataset_count += 1
                        copied_logical_bytes += committed * bytes_per_record
                stream_axes = {'full': (rebuilt.full_step, rebuilt.full_time), 'acceleration': (rebuilt.acceleration_step, rebuilt.acceleration_time), 'diagnostics': (rebuilt.diagnostic_step, rebuilt.diagnostic_time), 'tracks': (rebuilt.track_step, rebuilt.track_time)}
                for stream, (step_axis, time_axis) in stream_axes.items():
                    if int(step_axis.shape[0]) == 0:
                        rebuilt._stream_coordinates[stream] = None
                    else:
                        rebuilt._stream_coordinates[stream] = (int(step_axis[-1]), float(time_axis[-1]))
                rebuilt.file.attrs.modify('writer_complete', False)
                rebuilt.file.attrs.modify('recovery_committed_step', int(committed_step))
                rebuilt.file.attrs.modify('recovery_generation', str(generation_name))
                remaining_steps = [coordinate[0] for coordinate in rebuilt._stream_coordinates.values() if coordinate is not None]
                rebuilt.file.attrs.modify('last_completed_step', max(remaining_steps) if remaining_steps else -1)
                rebuilt._update_counts()
                rebuilt.file.flush()
                rebuilt.close(completed=False)
                rebuilt = None
                if progress_callback is not None:
                    progress_callback({'stage': 'rebuild_closed', 'committed_step': int(committed_step), 'generation': str(generation_name)})
            return {'source_observed_lengths': observed_lengths, 'committed_lengths': normalized_lengths, 'copied_dataset_count': int(copied_dataset_count), 'copied_logical_bytes': int(copied_logical_bytes)}
        except Exception:
            if rebuilt is not None:
                rebuilt.close(completed=False)
            raise

    @staticmethod
    def temporal_stream_paths(policy: TieredStoragePolicyV2) -> dict[str, tuple[str, ...]]:
        """Return the unique mapping of four temporal streams to fixed HDF5 dataset paths."""
        return {'full': ('snapshots/full/step', 'snapshots/full/time_internal', 'snapshots/full/position', 'snapshots/full/velocity'), 'acceleration': ('snapshots/acceleration/step', 'snapshots/acceleration/time_internal') + (('snapshots/acceleration/value',) if policy.save_acceleration else ()), 'diagnostics': ('diagnostics/step', 'diagnostics/time_internal', 'diagnostics/kinetic_energy', 'diagnostics/potential_energy', 'diagnostics/total_energy', 'diagnostics/potential_standard_error', 'diagnostics/sampled_pair_count', 'diagnostics/total_pair_count', 'diagnostics/energy_mode_code', 'diagnostics/angular_momentum', 'diagnostics/center_of_mass'), 'tracks': ('tracks/step', 'tracks/time_internal', 'tracks/position', 'tracks/velocity')}

    @staticmethod
    def _normalize_stream_lengths(lengths: Mapping[str, int], label: str) -> dict[str, int]:
        """Normalize external stream lengths to nonnegative native integers and reject missing or extra keys."""
        required_streams = {'full', 'acceleration', 'diagnostics', 'tracks'}
        if set(lengths) != required_streams:
            raise ValueError(f'{label} must contain exactly full, acceleration, diagnostics and tracks.')
        normalized: dict[str, int] = {}
        for stream in sorted(required_streams):
            value = lengths[stream]
            if isinstance(value, (bool, np.bool_)) or not isinstance(value, Integral) or int(value) < 0:
                raise ValueError(f'{label}.{stream} must be a nonnegative integer.')
            normalized[stream] = int(value)
        return normalized

    def write_committed_delta(self, destination_path: str | Path, start_lengths: Mapping[str, int], end_lengths: Mapping[str, int], generation_name: str, parent_generation: str | None, config_digest: str, state_digest: str) -> dict[str, Any]:
        """Copy only newly jointly committed records into an independent, closed, hashable recovery delta."""
        if self.file is None or not self.file.id.valid:
            raise RuntimeError('The main HDF5 writer is closed; cannot create a committed delta.')
        normalized_start = self._normalize_stream_lengths(start_lengths, 'start_lengths')
        normalized_end = self._normalize_stream_lengths(end_lengths, 'end_lengths')
        for stream in sorted(normalized_start):
            if normalized_end[stream] < normalized_start[stream]:
                raise ValueError(f'{stream} has a committed endpoint before its starting point.')
        destination = Path(destination_path)
        if destination.exists():
            raise FileExistsError(f'Committed delta already exists: {destination}')
        self.file.flush()
        stream_paths = self.temporal_stream_paths(self.policy)
        delta: h5py.File | None = None
        copied_dataset_count = 0
        copied_logical_bytes = 0
        try:
            delta = h5py.File(destination, 'x', libver='latest')
            delta.attrs['schema_version'] = COMMITTED_DELTA_SCHEMA_VERSION
            delta.attrs['source_schema_version'] = SCHEMA_VERSION
            delta.attrs['generation'] = str(generation_name)
            delta.attrs['parent_generation'] = str(parent_generation) if parent_generation is not None else 'none'
            delta.attrs['config_digest'] = str(config_digest)
            delta.attrs['initial_state_digest'] = str(state_digest)
            delta.attrs['start_lengths_json'] = json.dumps(normalized_start, sort_keys=True, separators=(',', ':'))
            delta.attrs['end_lengths_json'] = json.dumps(normalized_end, sort_keys=True, separators=(',', ':'))
            delta.attrs['delta_complete'] = False
            for stream, paths in stream_paths.items():
                start = normalized_start[stream]
                end = normalized_end[stream]
                count = end - start
                for dataset_path in paths:
                    source = self.file[dataset_path]
                    if int(source.shape[0]) < end:
                        raise RuntimeError(f'Main HDF5 dataset {dataset_path} is shorter than committed endpoint {end}。')
                if count == 0:
                    continue
                for dataset_path in paths:
                    source = self.file[dataset_path]
                    delta.require_group(str(Path(dataset_path).parent))
                    bytes_per_record = int(np.prod(source.shape[1:], dtype=np.int64) if source.ndim > 1 else 1) * int(source.dtype.itemsize)
                    chunk_records = max(1, min(count, 4 * 1024 * 1024 // max(1, bytes_per_record)))
                    target_shape = (count,) + tuple(source.shape[1:])
                    chunk_shape = (chunk_records,) + tuple(source.shape[1:])
                    target = delta.create_dataset(dataset_path, shape=target_shape, dtype=source.dtype, chunks=chunk_shape, compression='lzf', shuffle=True, fletcher32=True)
                    batch_size = max(1, min(256, 32 * 1024 * 1024 // max(1, bytes_per_record)))
                    for offset in range(0, count, batch_size):
                        batch_stop = min(count, offset + batch_size)
                        target[offset:batch_stop] = source[start + offset:start + batch_stop]
                    copied_dataset_count += 1
                    copied_logical_bytes += count * bytes_per_record
            delta.attrs['dataset_count'] = int(copied_dataset_count)
            delta.attrs['logical_bytes'] = int(copied_logical_bytes)
            delta.attrs.modify('delta_complete', True)
            delta.flush()
            delta.close()
            delta = None
            return {'start_lengths': normalized_start, 'end_lengths': normalized_end, 'copied_dataset_count': int(copied_dataset_count), 'copied_logical_bytes': int(copied_logical_bytes)}
        except Exception:
            if delta is not None and delta.id.valid:
                delta.close()
            raise

    @classmethod
    def rebuild_from_committed_deltas(cls, destination_path: str | Path, delta_chain: Sequence[Mapping[str, Any]], particle_ids: np.ndarray, masses: np.ndarray, components: np.ndarray, tracked_indices: np.ndarray, policy: TieredStoragePolicyV2, metadata: Mapping[str, str | int | float | bool], expected_final_lengths: Mapping[str, int], final_committed_step: int, final_generation_name: str, config_digest: str, state_digest: str) -> dict[str, Any]:
        """Reconstruct the complete jointly committed prefix from immutable deltas whose hashes were verified by the caller."""
        normalized_final = cls._normalize_stream_lengths(expected_final_lengths, 'expected_final_lengths')
        if len(delta_chain) == 0:
            raise ValueError('delta_chain must not be empty.')
        destination = Path(destination_path)
        if destination.exists():
            raise FileExistsError(f'Delta-chain reconstruction target already exists: {destination}')
        rebuilt = cls(destination, particle_ids=particle_ids, masses=masses, components=components, tracked_indices=tracked_indices, policy=policy, metadata=metadata, enable_swmr=False)
        stream_paths = cls.temporal_stream_paths(policy)
        expected_start = {'full': 0, 'acceleration': 0, 'diagnostics': 0, 'tracks': 0}
        replayed_dataset_count = 0
        replayed_logical_bytes = 0
        try:
            for entry in delta_chain:
                delta_path = Path(entry['path'])
                generation_name = str(entry['generation'])
                start_lengths = cls._normalize_stream_lengths(entry['start_lengths'], f'{generation_name}.start_lengths')
                end_lengths = cls._normalize_stream_lengths(entry['end_lengths'], f'{generation_name}.end_lengths')
                if start_lengths != expected_start:
                    raise RuntimeError(f'Delta chain is discontinuous at {generation_name} .')
                with h5py.File(delta_path, 'r', libver='latest') as delta:
                    if str(delta.attrs.get('schema_version', '')) != COMMITTED_DELTA_SCHEMA_VERSION:
                        raise RuntimeError(f'Committed delta {generation_name} has an incompatible schema.')
                    if str(delta.attrs.get('source_schema_version', '')) != SCHEMA_VERSION:
                        raise RuntimeError(f'Committed delta {generation_name} has an incompatible source schema.')
                    if str(delta.attrs.get('generation', '')) != generation_name:
                        raise RuntimeError(f'Committed delta {generation_name} has an inconsistent internal name.')
                    expected_parent_generation = str(entry.get('parent_generation')) if entry.get('parent_generation') is not None else 'none'
                    if str(delta.attrs.get('parent_generation', '')) != expected_parent_generation:
                        raise RuntimeError(f'Committed delta {generation_name} has an inconsistent parent generation.')
                    if str(delta.attrs.get('config_digest', '')) != str(config_digest):
                        raise RuntimeError(f'Committed delta {generation_name} has an inconsistent configuration digest.')
                    if str(delta.attrs.get('initial_state_digest', '')) != str(state_digest):
                        raise RuntimeError(f'Committed delta {generation_name} has an inconsistent initial-state digest.')
                    if not bool(delta.attrs.get('delta_complete', False)):
                        raise RuntimeError(f'Committed delta {generation_name} is not marked complete.')
                    if cls._normalize_stream_lengths(json.loads(str(delta.attrs.get('start_lengths_json', '{}'))), 'delta.start_lengths') != start_lengths:
                        raise RuntimeError(f'Committed delta {generation_name} has inconsistent starting metadata.')
                    if cls._normalize_stream_lengths(json.loads(str(delta.attrs.get('end_lengths_json', '{}'))), 'delta.end_lengths') != end_lengths:
                        raise RuntimeError(f'Committed delta {generation_name} has inconsistent endpoint metadata.')
                    for stream, paths in stream_paths.items():
                        start = start_lengths[stream]
                        end = end_lengths[stream]
                        count = end - start
                        if count < 0:
                            raise RuntimeError(f'Committed delta {generation_name} stream {stream} has negative length.')
                        if int(rebuilt.file[paths[0]].shape[0]) != start:
                            raise RuntimeError(f'Reconstruction target stream {stream} length does not stop at {start}。')
                        if count == 0:
                            if any((path in delta for path in paths)):
                                raise RuntimeError(f'Committed delta {generation_name} empty stream {stream} still contains datasets.')
                            continue
                        if any((path not in delta for path in paths)):
                            raise RuntimeError(f'Committed delta {generation_name} stream {stream} has an incomplete dataset.')
                        for dataset_path in paths:
                            source = delta[dataset_path]
                            target = rebuilt.file[dataset_path]
                            if int(source.shape[0]) != count:
                                raise RuntimeError(f'Committed delta {generation_name} stream {dataset_path} has inconsistent lengths.')
                            if tuple(source.shape[1:]) != tuple(target.shape[1:]):
                                raise RuntimeError(f'Committed delta {generation_name} stream {dataset_path} has an inconsistent shape.')
                            if source.dtype != target.dtype:
                                raise RuntimeError(f'Committed delta {generation_name} stream {dataset_path} has an inconsistent dtype.')
                            target.resize(end, axis=0)
                            bytes_per_record = int(np.prod(source.shape[1:], dtype=np.int64) if source.ndim > 1 else 1) * int(source.dtype.itemsize)
                            batch_size = max(1, min(256, 32 * 1024 * 1024 // max(1, bytes_per_record)))
                            for offset in range(0, count, batch_size):
                                batch_stop = min(count, offset + batch_size)
                                target[start + offset:start + batch_stop] = source[offset:batch_stop]
                            replayed_dataset_count += 1
                            replayed_logical_bytes += count * bytes_per_record
                        appended_steps = np.asarray(rebuilt.file[paths[0]][start:end], dtype=np.int64)
                        appended_times = np.asarray(rebuilt.file[paths[1]][start:end], dtype=np.float64)
                        if np.any(np.diff(appended_steps) <= 0) or np.any(~np.isfinite(appended_times)) or np.any(np.diff(appended_times) <= 0):
                            raise RuntimeError(f'Committed delta {generation_name} stream {stream} timeline is not strictly increasing.')
                        if start > 0 and (int(rebuilt.file[paths[0]][start - 1]) >= int(appended_steps[0]) or float(rebuilt.file[paths[1]][start - 1]) >= float(appended_times[0])):
                            raise RuntimeError(f'Committed delta {generation_name} stream {stream} timeline is not increasing across segments.')
                expected_start = dict(end_lengths)
            if expected_start != normalized_final:
                raise RuntimeError('Delta-chain endpoint disagrees with the authoritative jointly committed lengths.')
            stream_axes = {'full': (rebuilt.full_step, rebuilt.full_time), 'acceleration': (rebuilt.acceleration_step, rebuilt.acceleration_time), 'diagnostics': (rebuilt.diagnostic_step, rebuilt.diagnostic_time), 'tracks': (rebuilt.track_step, rebuilt.track_time)}
            for stream, (step_axis, time_axis) in stream_axes.items():
                if int(step_axis.shape[0]) == 0:
                    rebuilt._stream_coordinates[stream] = None
                else:
                    rebuilt._stream_coordinates[stream] = (int(step_axis[-1]), float(time_axis[-1]))
            rebuilt.file.attrs.modify('writer_complete', False)
            rebuilt.file.attrs.modify('recovery_committed_step', int(final_committed_step))
            rebuilt.file.attrs.modify('recovery_generation', str(final_generation_name))
            remaining_steps = [coordinate[0] for coordinate in rebuilt._stream_coordinates.values() if coordinate is not None]
            rebuilt.file.attrs.modify('last_completed_step', max(remaining_steps) if remaining_steps else -1)
            rebuilt._update_counts()
            rebuilt.file.flush()
            rebuilt.close(completed=False)
            rebuilt = None
            return {'delta_count': int(len(delta_chain)), 'replayed_dataset_count': int(replayed_dataset_count), 'replayed_logical_bytes': int(replayed_logical_bytes), 'final_lengths': normalized_final}
        except Exception:
            if rebuilt is not None:
                rebuilt.close(completed=False)
            raise

    @staticmethod
    def _require_integer_source(array: np.ndarray, name: str) -> None:
        """Reject floating-point, boolean and string identifiers before any coercion."""
        if array.ndim != 1:
            raise ValueError(f'{name} must be a one-dimensional integer array.')
        if array.dtype.kind not in 'iu' or array.dtype.kind == 'b':
            raise ValueError(f'{name} must be a genuine integer array; silent truncation is forbidden.')

    def _validate_static_arrays(self) -> None:
        """Validate one-to-one alignment of static particle tables and subsequent vector arrays."""
        particle_count = int(self.particle_ids.size)
        if particle_count <= 0:
            raise ValueError('At least one particle is required.')
        if self.masses.shape != (particle_count,):
            raise ValueError('masses and particle_ids must have equal lengths.')
        if self.components.shape != (particle_count,):
            raise ValueError('components and particle_ids must have equal lengths.')
        if np.unique(self.particle_ids).size != particle_count:
            raise ValueError('particle_ids must be unique.')
        if np.any(self.particle_ids < 0):
            raise ValueError('particle_ids must not be negative.')
        if not np.all(np.isfinite(self.masses)) or np.any(self.masses < 0.0):
            raise ValueError('masses must be finite and nonnegative.')
        if np.any(self.components < 0):
            raise ValueError('components must not be negative.')
        if np.any(self.tracked_indices < 0) or np.any(self.tracked_indices >= particle_count):
            raise ValueError('tracked_indices contains out-of-bounds particles.')
        if np.unique(self.tracked_indices).size != self.tracked_indices.size:
            raise ValueError('tracked_indices must not contain duplicates.')

    @staticmethod
    def _time_dataset(group: h5py.Group, name: str, dtype: str) -> h5py.Dataset:
        """Create a one-dimensional time index extensible without a fixed upper bound."""
        return group.create_dataset(name, shape=(0,), maxshape=(None,), chunks=(256,), dtype=dtype)

    @staticmethod
    def _vector_dataset(group: h5py.Group, name: str, object_count: int, compression: str | None='gzip') -> h5py.Dataset:
        """Create a vector dataset with dimensions time, object and vector component."""
        chunk_objects = max(1, min(object_count, 1024))
        object_maxshape = None if object_count == 0 else object_count
        return group.create_dataset(name, shape=(0, object_count, 3), maxshape=(None, object_maxshape, 3), chunks=(1, chunk_objects, 3), dtype='f8', compression=compression, shuffle=bool(compression))

    def _create_layout(self, metadata: Mapping[str, str | int | float | bool]) -> None:
        """Create the complete fixed v2 layout before SWMR disallows new objects."""
        reserved_keys = {'schema_version', 'schema', 'n_particles', 'n_tracks', 'writer_complete', 'last_completed_step', 'full_snapshot_count', 'acceleration_snapshot_count', 'diagnostic_count', 'track_snapshot_count'}
        normalized_metadata: dict[str, str | int | float | bool] = {}
        for key, value in metadata.items():
            normalized_key = str(key)
            if normalized_key in reserved_keys:
                raise ValueError(f'metadata must not overwrite reserved attribute {normalized_key}。')
            if not isinstance(value, (str, bool, np.bool_, Integral, Real)):
                raise ValueError(f'metadata[{normalized_key}] is not a supported scalar type.')
            if isinstance(value, Real) and (not isinstance(value, (bool, np.bool_))) and (not math.isfinite(float(value))):
                raise ValueError(f'metadata[{normalized_key}] must be finite.')
            normalized_metadata[normalized_key] = value
        self.file.attrs['schema_version'] = SCHEMA_VERSION
        self.file.attrs['schema'] = SCHEMA_VERSION
        self.file.attrs['n_particles'] = self.particle_count
        self.file.attrs['n_tracks'] = self.track_count
        self.file.attrs['writer_complete'] = False
        self.file.attrs['last_completed_step'] = -1
        for key, value in normalized_metadata.items():
            self.file.attrs[key] = value
        particles = self.file.create_group('particles')
        particles.create_dataset('id', data=self.particle_ids)
        particles.create_dataset('mass', data=self.masses)
        particles.create_dataset('component', data=self.components)
        snapshots = self.file.create_group('snapshots')
        full = snapshots.create_group('full')
        self.full_step = self._time_dataset(full, 'step', 'i8')
        self.full_time = self._time_dataset(full, 'time_internal', 'f8')
        self.full_position = self._vector_dataset(full, 'position', self.particle_count)
        self.full_velocity = self._vector_dataset(full, 'velocity', self.particle_count)
        acceleration = snapshots.create_group('acceleration')
        acceleration.attrs['enabled'] = bool(self.policy.save_acceleration)
        self.acceleration_step = self._time_dataset(acceleration, 'step', 'i8')
        self.acceleration_time = self._time_dataset(acceleration, 'time_internal', 'f8')
        self.acceleration_value = self._vector_dataset(acceleration, 'value', self.particle_count) if self.policy.save_acceleration else None
        diagnostics = self.file.create_group('diagnostics')
        diagnostics.attrs['energy_diagnostic_schema'] = 'galaxy-lab/energy-diagnostic-v2'
        diagnostics.attrs['energy_mode_code_json'] = '{"0":"unspecified","1":"exact","2":"fixed_pair_monte_carlo"}'
        self.diagnostic_step = self._time_dataset(diagnostics, 'step', 'i8')
        self.diagnostic_time = self._time_dataset(diagnostics, 'time_internal', 'f8')
        self.kinetic = self._time_dataset(diagnostics, 'kinetic_energy', 'f8')
        self.potential = self._time_dataset(diagnostics, 'potential_energy', 'f8')
        self.total_energy = self._time_dataset(diagnostics, 'total_energy', 'f8')
        self.potential_standard_error = self._time_dataset(diagnostics, 'potential_standard_error', 'f8')
        self.sampled_pair_count = self._time_dataset(diagnostics, 'sampled_pair_count', 'i8')
        self.total_pair_count = self._time_dataset(diagnostics, 'total_pair_count', 'i8')
        self.energy_mode_code = self._time_dataset(diagnostics, 'energy_mode_code', 'i1')
        self.angular_momentum = diagnostics.create_dataset('angular_momentum', shape=(0, 3), maxshape=(None, 3), chunks=(256, 3), dtype='f8')
        self.center_of_mass = diagnostics.create_dataset('center_of_mass', shape=(0, 3), maxshape=(None, 3), chunks=(256, 3), dtype='f8')
        tracks = self.file.create_group('tracks')
        tracks.create_dataset('particle_index', data=self.tracked_indices)
        self.track_step = self._time_dataset(tracks, 'step', 'i8')
        self.track_time = self._time_dataset(tracks, 'time_internal', 'f8')
        self.track_position = self._vector_dataset(tracks, 'position', self.track_count, compression=None)
        self.track_velocity = self._vector_dataset(tracks, 'velocity', self.track_count, compression=None)
        self._update_counts()

    @staticmethod
    def _append_scalar(dataset: h5py.Dataset, value: int | float) -> None:
        """Extend a scalar dataset and write one value."""
        old_size = dataset.shape[0]
        dataset.resize(old_size + 1, axis=0)
        dataset[old_size] = value

    @staticmethod
    def _append_array(dataset: h5py.Dataset, value: np.ndarray) -> None:
        """Extend the time dimension and write one shape-validated array."""
        old_size = dataset.shape[0]
        dataset.resize(old_size + 1, axis=0)
        dataset[old_size] = value

    @staticmethod
    def _require_vectors(value: np.ndarray, object_count: int, name: str) -> np.ndarray:
        """Normalize vectors to double precision and reject silent broadcasting."""
        array = np.asarray(value, dtype=np.float64)
        if array.shape != (object_count, 3):
            raise ValueError(f'{name} must have shape ({object_count}, 3)。')
        if not np.all(np.isfinite(array)):
            raise ValueError(f'{name} contains NaN or infinity.')
        return array

    def _require_record_coordinates(self, stream: str, step: int, time_internal: float) -> tuple[int, float]:
        """Reject boolean/fractional steps, nonfinite times and backward time within a stream."""
        if isinstance(step, (bool, np.bool_)) or not isinstance(step, Integral) or int(step) < 0:
            raise ValueError('step must be a nonnegative integer.')
        normalized_time = float(time_internal)
        if not math.isfinite(normalized_time) or normalized_time < 0.0:
            raise ValueError('time_internal must be finite and nonnegative.')
        normalized_step = int(step)
        previous = self._stream_coordinates[stream]
        if previous is not None and (normalized_step <= previous[0] or normalized_time <= previous[1]):
            raise ValueError(f'{stream} timeline must be strictly increasing.')
        return (normalized_step, normalized_time)

    def _mark_record_coordinates(self, stream: str, step: int, time_internal: float) -> None:
        """Advance stream coordinates only after a complete record has been written."""
        self._stream_coordinates[stream] = (step, time_internal)

    def append_full_snapshot(self, step: int, time_internal: float, position: np.ndarray, velocity: np.ndarray) -> None:
        """Save all particle positions and velocities without implicitly computing accelerations."""
        normalized_step, normalized_time = self._require_record_coordinates('full', step, time_internal)
        position_array = self._require_vectors(position, self.particle_count, 'position')
        velocity_array = self._require_vectors(velocity, self.particle_count, 'velocity')
        self._append_scalar(self.full_step, normalized_step)
        self._append_scalar(self.full_time, normalized_time)
        self._append_array(self.full_position, position_array)
        self._append_array(self.full_velocity, velocity_array)
        self._mark_record_coordinates('full', normalized_step, normalized_time)
        self._commit_step(normalized_step)

    def append_acceleration(self, step: int, time_internal: float, value: np.ndarray) -> None:
        """Save all particle accelerations independently after an explicit caller refresh."""
        normalized_step, normalized_time = self._require_record_coordinates('acceleration', step, time_internal)
        if not self.policy.save_acceleration or self.acceleration_value is None:
            raise RuntimeError('Acceleration saving is disabled by the current policy.')
        acceleration_array = self._require_vectors(value, self.particle_count, 'acceleration')
        self._append_scalar(self.acceleration_step, normalized_step)
        self._append_scalar(self.acceleration_time, normalized_time)
        self._append_array(self.acceleration_value, acceleration_array)
        self._mark_record_coordinates('acceleration', normalized_step, normalized_time)
        self._commit_step(normalized_step)

    def append_diagnostics(self, step: int, time_internal: float, kinetic_energy: float, potential_energy: float, angular_momentum: np.ndarray, center_of_mass: np.ndarray, potential_standard_error: float=0.0, sampled_pair_count: int=0, total_pair_count: int=0, energy_mode: str='unspecified') -> None:
        """Save compact high-frequency global diagnostics so sparse snapshots do not hide conservation drift."""
        normalized_step, normalized_time = self._require_record_coordinates('diagnostics', step, time_internal)
        angular = np.asarray(angular_momentum, dtype=np.float64)
        center = np.asarray(center_of_mass, dtype=np.float64)
        if angular.shape != (3,) or center.shape != (3,):
            raise ValueError('Angular momentum and center of mass must be vectors with three components.')
        kinetic = float(kinetic_energy)
        potential = float(potential_energy)
        standard_error = float(potential_standard_error)
        if not np.all(np.isfinite(angular)) or not np.all(np.isfinite(center)):
            raise ValueError('Angular momentum and center of mass must be finite.')
        if not math.isfinite(kinetic) or not math.isfinite(potential):
            raise ValueError('Kinetic and potential energies must be finite.')
        if not math.isfinite(standard_error) or standard_error < 0.0:
            raise ValueError('Potential energy standard error must be finite and nonnegative.')
        if isinstance(sampled_pair_count, (bool, np.bool_)) or not isinstance(sampled_pair_count, Integral) or int(sampled_pair_count) < 0:
            raise ValueError('sampled_pair_count must be a nonnegative integer.')
        if isinstance(total_pair_count, (bool, np.bool_)) or not isinstance(total_pair_count, Integral) or int(total_pair_count) < 0:
            raise ValueError('total_pair_count must be a nonnegative integer.')
        normalized_sampled_pairs = int(sampled_pair_count)
        normalized_total_pairs = int(total_pair_count)
        if normalized_sampled_pairs > normalized_total_pairs and normalized_total_pairs > 0:
            raise ValueError('sampled_pair_count must not exceed total_pair_count.')
        mode_codes = {'unspecified': 0, 'exact': 1, 'fixed_pair_monte_carlo': 2}
        if str(energy_mode) not in mode_codes:
            raise ValueError('energy_mode must be unspecified, exact or fixed_pair_monte_carlo.')
        normalized_mode = str(energy_mode)
        if normalized_mode == 'exact' and normalized_sampled_pairs != normalized_total_pairs:
            raise ValueError('Exact mode requires sampled_pair_count == total_pair_count.')
        if normalized_mode == 'fixed_pair_monte_carlo' and (normalized_sampled_pairs <= 0 or normalized_total_pairs <= normalized_sampled_pairs):
            raise ValueError('fixed_pair_monte_carlo mode requires 0 < sampled_pair_count < total_pair_count.')
        total = kinetic + potential
        if not math.isfinite(total):
            raise ValueError('Total energy overflowed to a nonfinite value.')
        self._append_scalar(self.diagnostic_step, normalized_step)
        self._append_scalar(self.diagnostic_time, normalized_time)
        self._append_scalar(self.kinetic, kinetic)
        self._append_scalar(self.potential, potential)
        self._append_scalar(self.total_energy, total)
        self._append_scalar(self.potential_standard_error, standard_error)
        self._append_scalar(self.sampled_pair_count, normalized_sampled_pairs)
        self._append_scalar(self.total_pair_count, normalized_total_pairs)
        self._append_scalar(self.energy_mode_code, mode_codes[normalized_mode])
        self._append_array(self.angular_momentum, angular)
        self._append_array(self.center_of_mass, center)
        self._mark_record_coordinates('diagnostics', normalized_step, normalized_time)
        self._commit_step(normalized_step)

    def append_tracks(self, step: int, time_internal: float, position: np.ndarray, velocity: np.ndarray) -> None:
        """Save fixed particle tracks; zero tracked particles still produce a valid empty time series."""
        normalized_step, normalized_time = self._require_record_coordinates('tracks', step, time_internal)
        position_array = self._require_vectors(position, self.track_count, 'track position')
        velocity_array = self._require_vectors(velocity, self.track_count, 'track velocity')
        self._append_scalar(self.track_step, normalized_step)
        self._append_scalar(self.track_time, normalized_time)
        self._append_array(self.track_position, position_array)
        self._append_array(self.track_velocity, velocity_array)
        self._mark_record_coordinates('tracks', normalized_step, normalized_time)
        self._commit_step(normalized_step)

    def _commit_step(self, step: int) -> None:
        """Flush written data so independent SWMR readers can see complete new records."""
        self.file.attrs.modify('last_completed_step', max(int(self.file.attrs['last_completed_step']), int(step)))
        self._update_counts()
        self.file.flush()

    def _update_counts(self) -> None:
        """Write lengths of the four timelines into root attributes for quick inventory reads."""
        self.file.attrs['full_snapshot_count'] = int(self.full_step.shape[0])
        self.file.attrs['acceleration_snapshot_count'] = int(self.acceleration_step.shape[0])
        self.file.attrs['diagnostic_count'] = int(self.diagnostic_step.shape[0])
        self.file.attrs['track_snapshot_count'] = int(self.track_step.shape[0])

    def stream_lengths(self) -> dict[str, int]:
        """Return actual lengths of the four main streams for an external joint commit pointer."""
        return {'full': int(self.full_step.shape[0]), 'acceleration': int(self.acceleration_step.shape[0]), 'diagnostics': int(self.diagnostic_step.shape[0]), 'tracks': int(self.track_step.shape[0])}

    def close(self, completed: bool=True) -> None:
        """Mark writer status and close the file; exceptional exits may retain an incomplete marker."""
        if self.file is not None and self.file.id.valid:
            self.file.attrs.modify('writer_complete', bool(completed))
            self._update_counts()
            self.file.flush()
            self.file.close()

    def __enter__(self) -> 'TieredHDF5WriterV2':
        """Support context-manager use so normal execution closes the scientific archive."""
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        """Mark complete only without exceptions; preserve writer_complete=False on failure."""
        self.close(completed=exc_type is None)
