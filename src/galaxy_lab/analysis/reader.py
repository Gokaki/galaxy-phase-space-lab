from dataclasses import dataclass
import json
from pathlib import Path
import h5py
import numpy as np
from galaxy_lab.analysis.mass_assignment import assign_mass_to_grid

@dataclass
class Snapshot:
    key: str
    time_internal: float
    position: np.ndarray
    velocity: np.ndarray
    mass: np.ndarray
    particle_id: np.ndarray
    component_id: np.ndarray
    diagnostics: dict

class RunReader:

    def __init__(self, path):
        self.path = Path(path)

    def keys(self):
        with h5py.File(self.path, 'r') as f:
            return sorted(f['snapshots'].keys())

    def snapshot(self, key=None):
        with h5py.File(self.path, 'r') as f:
            key = key or sorted(f['snapshots'].keys())[-1]
            g = f['snapshots'][key]
            arrays = [np.asarray(g[n]) for n in ('position', 'velocity', 'mass', 'particle_id', 'component_id')]
            return Snapshot(key, float(g.attrs['time_internal']), *arrays, json.loads(g.attrs['diagnostics_json']))

    def metadata(self):
        with h5py.File(self.path, 'r') as f:
            return dict(f.attrs)

def density_grid(snapshot, cell_size, limits=None, assignment='ngp', boundary='drop', return_accounting=False):
    pos = snapshot.position
    if limits is None:
        extent = float(np.quantile(np.abs(pos), 0.995))
        limits = [(-extent, extent)] * 3
    edges = [np.arange(lo, hi + cell_size, cell_size) for lo, hi in limits]
    result = assign_mass_to_grid(pos, snapshot.mass, edges, scheme=assignment, boundary=boundary)
    density = result.mass_grid / cell_size ** 3
    if return_accounting:
        return (density, list(result.edges), result.accounting())
    return (density, list(result.edges))
