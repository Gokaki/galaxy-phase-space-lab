from importlib.metadata import PackageNotFoundError, version
import json
from pathlib import Path
import platform
import numpy as np
from galaxy_lab.analysis.diagnostics import summarize
from galaxy_lab.backends.agama_backend import AgamaBackend
from galaxy_lab.backends.rebound_backend import ReboundBackend
from galaxy_lab.storage.hdf5 import HDF5RunWriter
from galaxy_lab.units.system import UnitSystem
from galaxy_lab.validation.bridge import compare_accelerations, radial_force_bias
from galaxy_lab.validation.hernquist import radial_profile

def _version(name):
    try:
        return version(name)
    except PackageNotFoundError:
        return 'not-installed-as-package'

def provenance():
    return {'python': platform.python_version(), 'platform': platform.platform(), 'numpy': np.__version__, 'agama': _version('agama'), 'rebound': _version('rebound'), 'h5py': _version('h5py'), 'energy_convention': 'K - sum(i<j) G mi mj / sqrt(rij^2 + epsilon^2)'}

def run_v1(spec, run_dir):
    """Execute the narrow, auditable first scientific loop."""
    if len(spec.components) != 1:
        raise NotImplementedError('V1 accepts exactly one live Hernquist component')
    run_dir = Path(run_dir)
    component = spec.components[0]
    units = UnitSystem()
    agama = AgamaBackend()
    state = agama.sample_hernquist(component, spec.seed)
    backend = ReboundBackend().initialize(state, spec, units)
    agama_acc = agama.acceleration(component, state.position)
    rebound_acc = backend.accelerations()
    bridge = compare_accelerations(agama_acc, rebound_acc)
    bridge['radial_bins'] = radial_force_bias(state.position, agama_acc, rebound_acc)
    (run_dir / 'bridge_validation.json').write_text(json.dumps(bridge, indent=2))
    radii = np.linalg.norm(state.position, axis=1)
    lo = max(np.quantile(radii[radii > 0], 0.001), component.scale_radius_kpc * 0.0001)
    hi = np.quantile(radii, 0.999)
    rmid, rho = radial_profile(state.position, state.mass, np.geomspace(lo, hi, 41))
    np.savetxt(run_dir / 'initial_density_profile.csv', np.column_stack((rmid, rho)), delimiter=',', header='radius_kpc,sampled_density_msun_per_kpc3', comments='')
    dt = units.myr_to_internal(spec.dt_myr)
    total_steps = int(round(spec.duration_myr / spec.dt_myr))
    with HDF5RunWriter(run_dir / 'science.h5', spec, units, provenance()) as writer:
        writer.write_snapshot(0, 0.0, state, summarize(state, backend.energy()))
        snapshot_index = 1
        for step in range(1, total_steps + 1):
            backend.integrate_to(step * dt)
            if step % spec.output_every_steps == 0 or step == total_steps:
                current = backend.snapshot()
                writer.write_snapshot(snapshot_index, step * dt, current, summarize(current, backend.energy()))
                snapshot_index += 1
    backend.checkpoint(run_dir / 'checkpoint.bin')
    return {'snapshots': snapshot_index, 'steps': total_steps, 'bridge': bridge, 'science_hdf5': 'science.h5', 'checkpoint': 'checkpoint.bin'}
