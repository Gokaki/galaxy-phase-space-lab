"""Assign mass to regular 3D grid centers using NGP, CIC or TSC and audit boundary mass explicitly."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class MassAssignmentResult:
    mass_grid: np.ndarray
    edges: tuple[np.ndarray, np.ndarray, np.ndarray]
    scheme: str
    boundary: str
    input_mass: float
    deposited_mass: float
    dropped_mass: float
    conservation_residual: float

    def accounting(self) -> dict[str, float | str]:
        return {'scheme': self.scheme, 'boundary': self.boundary, 'input_mass': self.input_mass, 'deposited_mass': self.deposited_mass, 'dropped_mass': self.dropped_mass, 'conservation_residual': self.conservation_residual, 'deposited_fraction': self.deposited_mass / self.input_mass if self.input_mass != 0.0 else 1.0, 'dropped_fraction': self.dropped_mass / self.input_mass if self.input_mass != 0.0 else 0.0}

def _validate_inputs(position: np.ndarray, mass: np.ndarray, edges: list[np.ndarray] | tuple[np.ndarray, ...], scheme: str, boundary: str) -> tuple[np.ndarray, np.ndarray, tuple[np.ndarray, np.ndarray, np.ndarray], str, str]:
    position_array = np.asarray(position, dtype=np.float64)
    mass_array = np.asarray(mass, dtype=np.float64).reshape(-1)
    if position_array.ndim != 2 or position_array.shape[1] != 3:
        raise ValueError('position must have shape (N, 3)')
    if position_array.shape[0] != mass_array.size:
        raise ValueError('position and mass lengths must match')
    if not np.all(np.isfinite(position_array)):
        raise ValueError('position must contain only finite values')
    if not np.all(np.isfinite(mass_array)):
        raise ValueError('mass must contain only finite values')
    if np.any(mass_array < 0.0):
        raise ValueError('mass must be non-negative')
    if len(edges) != 3:
        raise ValueError('edges must contain exactly three axes')
    edge_arrays = tuple((np.asarray(axis, dtype=np.float64).reshape(-1) for axis in edges))
    for axis in edge_arrays:
        if axis.size < 2:
            raise ValueError('each edge axis must contain at least two values')
        if not np.all(np.isfinite(axis)) or not np.all(np.diff(axis) > 0.0):
            raise ValueError('edge axes must be finite and strictly increasing')
        spacing = np.diff(axis)
        if not np.allclose(spacing, spacing[0], rtol=1e-12, atol=1e-14 * max(1.0, abs(float(spacing[0])))):
            raise ValueError('mass assignment requires uniformly spaced edges')
    normalized_scheme = str(scheme).lower()
    normalized_boundary = str(boundary).lower()
    if normalized_scheme not in {'ngp', 'cic', 'tsc'}:
        raise ValueError('scheme must be one of: ngp, cic, tsc')
    if normalized_boundary not in {'drop', 'periodic', 'raise'}:
        raise ValueError('boundary must be one of: drop, periodic, raise')
    return (position_array, mass_array, edge_arrays, normalized_scheme, normalized_boundary)

def _axis_stencil(coordinate: np.ndarray, edges: np.ndarray, scheme: str, periodic: bool) -> tuple[np.ndarray, np.ndarray]:
    lower = float(edges[0])
    upper = float(edges[-1])
    spacing = float(edges[1] - edges[0])
    n_cells = edges.size - 1
    working = np.asarray(coordinate, dtype=np.float64)
    if periodic:
        working = lower + np.mod(working - lower, upper - lower)
    if scheme == 'ngp':
        index = np.floor((working - lower) / spacing).astype(np.int64)
        index = np.where(working == upper, n_cells - 1, index)
        return (index[:, None], np.ones((working.size, 1), dtype=np.float64))
    grid_coordinate = (working - lower) / spacing - 0.5
    if scheme == 'cic':
        left = np.floor(grid_coordinate).astype(np.int64)
        fraction = grid_coordinate - left
        indices = np.column_stack((left, left + 1))
        weights = np.column_stack((1.0 - fraction, fraction))
        return (indices, weights)
    nearest = np.floor(grid_coordinate + 0.5).astype(np.int64)
    indices = np.column_stack((nearest - 1, nearest, nearest + 1))
    distance = np.abs(grid_coordinate[:, None] - indices)
    weights = np.where(distance < 0.5, 0.75 - distance ** 2, np.where(distance < 1.5, 0.5 * (1.5 - distance) ** 2, 0.0))
    return (indices, weights)

def assign_mass_to_grid(position: np.ndarray, mass: np.ndarray, edges: list[np.ndarray] | tuple[np.ndarray, ...], scheme: str='ngp', boundary: str='drop') -> MassAssignmentResult:
    position_array, mass_array, edge_arrays, normalized_scheme, normalized_boundary = _validate_inputs(position, mass, edges, scheme, boundary)
    periodic = normalized_boundary == 'periodic'
    stencils = [_axis_stencil(position_array[:, axis], edge_arrays[axis], normalized_scheme, periodic) for axis in range(3)]
    shape = tuple((axis.size - 1 for axis in edge_arrays))
    mass_grid = np.zeros(shape, dtype=np.float64)
    dropped_mass = 0.0
    for x_slot in range(stencils[0][0].shape[1]):
        x_index = stencils[0][0][:, x_slot]
        x_weight = stencils[0][1][:, x_slot]
        for y_slot in range(stencils[1][0].shape[1]):
            y_index = stencils[1][0][:, y_slot]
            y_weight = stencils[1][1][:, y_slot]
            for z_slot in range(stencils[2][0].shape[1]):
                z_index = stencils[2][0][:, z_slot]
                z_weight = stencils[2][1][:, z_slot]
                contribution = mass_array * x_weight * y_weight * z_weight
                if periodic:
                    np.add.at(mass_grid, (x_index % shape[0], y_index % shape[1], z_index % shape[2]), contribution)
                    continue
                valid = (x_index >= 0) & (x_index < shape[0]) & (y_index >= 0) & (y_index < shape[1]) & (z_index >= 0) & (z_index < shape[2])
                nonzero_invalid = ~valid & (contribution != 0.0)
                if normalized_boundary == 'raise' and np.any(nonzero_invalid):
                    raise ValueError("particle assignment stencil extends beyond the grid under boundary='raise'")
                if np.any(valid):
                    np.add.at(mass_grid, (x_index[valid], y_index[valid], z_index[valid]), contribution[valid])
                if np.any(nonzero_invalid):
                    dropped_mass += float(np.sum(contribution[nonzero_invalid]))
    input_mass = float(np.sum(mass_array))
    deposited_mass = float(np.sum(mass_grid))
    if periodic:
        dropped_mass = 0.0
    conservation_residual = input_mass - deposited_mass - dropped_mass
    return MassAssignmentResult(mass_grid=mass_grid, edges=edge_arrays, scheme=normalized_scheme, boundary=normalized_boundary, input_mass=input_mass, deposited_mass=deposited_mass, dropped_mass=dropped_mass, conservation_residual=conservation_residual)
