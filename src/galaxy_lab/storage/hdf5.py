import json
import numpy as np

class HDF5RunWriter:

    def __init__(self, path, spec, units, provenance=None):
        import h5py
        self.file = h5py.File(path, 'w')
        self.file.attrs['schema'] = 'galaxy-lab/v1'
        self.file.attrs['config_json'] = json.dumps(spec.to_dict(), ensure_ascii=True)
        self.file.attrs['units_json'] = json.dumps(units.metadata())
        self.file.attrs['provenance_json'] = json.dumps(provenance or {}, ensure_ascii=True)
        self.snapshots = self.file.create_group('snapshots')

    def write_snapshot(self, index, time_internal, state, diagnostics):
        g = self.snapshots.create_group(f'{index:08d}')
        g.attrs['time_internal'] = time_internal
        for name in ('position', 'velocity', 'mass', 'particle_id', 'component_id'):
            g.create_dataset(name, data=getattr(state, name), compression='gzip', shuffle=True)
        g.attrs['diagnostics_json'] = json.dumps(diagnostics, default=lambda x: np.asarray(x).tolist())
        self.file.flush()

    def close(self):
        self.file.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()
