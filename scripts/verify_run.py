"""Read-only checks of a small production disk archive.

Direct recomputation is O(N**2) and is intended for small verification runs.
These checks do not establish physical convergence or long-term validity.
"""
from pathlib import Path
import argparse
import json
import sys
import h5py
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from galaxy_lab.io.tiered_hdf5_audit import audit_tiered_hdf5_v2
from galaxy_lab.units.system import UnitSystem


def verify(path: Path) -> dict:
    audit = audit_tiered_hdf5_v2(path, require_complete=True)
    with h5py.File(path, 'r') as f:
        spec = json.loads(f.attrs['spec_json'])
        pos = f['snapshots/full/position'][:]
        vel = f['snapshots/full/velocity'][:]
        mass = f['particles/mass'][:]
        particle_ids = f['particles/id'][:]
        times = f['snapshots/full/time_internal'][:]
        stored_energy = f['diagnostics/total_energy'][:]
        diag_steps = f['diagnostics/step'][:]
        snapshot_steps = f['snapshots/full/step'][:]
        diag_time = f['diagnostics/time_internal'][:]
        a_saved = f['snapshots/acceleration/value'][:]
        a_steps = f['snapshots/acceleration/step'][:]
    G = UnitSystem().G
    epsilon = spec['softening_au'] / 206264806.24709636
    pairs = np.triu_indices(len(mass), 1)
    energies = []
    acceleration_errors = []
    per_particle_force_errors = []
    for k, step in enumerate(snapshot_steps):
        dr = pos[k, pairs[0]] - pos[k, pairs[1]]
        radius = np.sqrt(np.sum(dr**2, axis=1) + epsilon**2)
        potential = -G * np.sum(mass[pairs[0]] * mass[pairs[1]] / radius)
        kinetic = 0.5 * np.sum(mass[:, None] * vel[k]**2)
        energies.append(float(kinetic + potential))
        if step in a_steps:
            # Vectorized direct force, independent of the production backend loop.
            displacement = pos[k][None, :, :] - pos[k][:, None, :]
            r2 = np.sum(displacement**2, axis=2) + epsilon**2
            np.fill_diagonal(r2, np.inf)
            expected_a = G * np.sum(displacement * (mass[None, :] / r2**1.5)[:, :, None], axis=1)
            actual_a = a_saved[np.flatnonzero(a_steps == step)[0]]
            denominator = max(float(np.max(np.abs(expected_a))), np.finfo(float).tiny)
            acceleration_errors.append(float(np.max(np.abs(actual_a - expected_a)) / denominator))
            # Keep every particle visible; normalization by the global maximum
            # alone can hide errors for particles in weaker fields.
            force_norm = np.linalg.norm(expected_a, axis=1)
            scale = np.where(force_norm > 0.0, force_norm, denominator)
            per_particle_force_errors.append(np.linalg.norm(actual_a - expected_a, axis=1) / scale)
    matched = [(i, int(np.flatnonzero(diag_steps == step)[0])) for i, step in enumerate(snapshot_steps) if step in diag_steps]
    energy_scale = max(max(map(abs, energies)), np.finfo(float).tiny)
    energy_recompute_error = max(abs(energies[i] - stored_energy[j]) / energy_scale for i,j in matched)
    if spec['self_gravity']:
        # A nonzero total-energy denominator is meaningful for this massive disk.
        energy_drift = float(np.max(np.abs(stored_energy - stored_energy[0])) / abs(stored_energy[0]))
        angular = np.sum(np.cross(pos, vel) * mass[None, :, None], axis=1)
        angular_drift = float(np.max(np.linalg.norm(angular - angular[0], axis=1)) / np.linalg.norm(angular[0]))
        metrics = {'maximum_relative_total_energy_drift':energy_drift,
                   'maximum_relative_total_angular_momentum_drift':angular_drift}
        numerical_pass = energy_drift < 1e-3 and angular_drift < 1e-10
    else:
        rp = pos[:,1:] - pos[:,0,None,:]
        rv = vel[:,1:] - vel[:,0,None,:]
        r = np.linalg.norm(rp, axis=2)
        h = np.cross(rp, rv)
        energy = 0.5 * np.sum(rv**2, axis=2) - G * spec['central_mass_msun'] / r
        specific_energy_drift = float(np.max(np.abs((energy - energy[0]) / energy[0])))
        h_drift = float(np.max(np.linalg.norm(h-h[0], axis=2) / np.linalg.norm(h[0],axis=1)))
        radial_drift = float(np.max(np.abs((r-r[0])/r[0])))
        omega = np.sqrt(G * spec['central_mass_msun'] / r[0]**3)
        angle = (times-times[0])[:,None] * omega[None,:]
        expected = np.empty_like(rp)
        expected[:,:,0] = rp[0,:,0]*np.cos(angle) - rp[0,:,1]*np.sin(angle)
        expected[:,:,1] = rp[0,:,0]*np.sin(angle) + rp[0,:,1]*np.cos(angle)
        expected[:,:,2] = 0
        closure = float(np.max(np.linalg.norm(rp-expected,axis=2)/r[0]))
        circular_force = -G * mass[0] * rp / np.sum(rp**2, axis=2)[:, :, None]**1.5
        per_tracer_orbit_error = np.max(np.linalg.norm(rp-expected,axis=2)/r[0],axis=0)
        per_tracer_force_error = np.zeros(len(mass)-1)
        for k, step in enumerate(snapshot_steps):
            if step in a_steps:
                actual = a_saved[np.flatnonzero(a_steps == step)[0],1:]
                error = np.linalg.norm(actual-circular_force[k],axis=1) / np.linalg.norm(circular_force[k],axis=1)
                per_tracer_force_error = np.maximum(per_tracer_force_error, error)
        metrics = {'maximum_relative_specific_energy_drift':specific_energy_drift,
                   'maximum_relative_specific_angular_momentum_drift':h_drift,
                   'maximum_relative_radial_drift':radial_drift,
                   'maximum_relative_analytic_circular_orbit_position_error':closure,
                   'per_tracer_analytic_checks':[
                       {'particle_id':int(particle_ids[i+1]),
                        'maximum_relative_circular_orbit_position_error':float(per_tracer_orbit_error[i]),
                        'maximum_relative_unsoftened_point_mass_force_error':float(per_tracer_force_error[i])}
                       for i in range(len(mass)-1)],
                   'global_energy_note':'Massless disk particles have zero contribution to global energy; use specific orbital invariants.'}
        numerical_pass = spec['softening_au'] == 0 and specific_energy_drift < 1e-10 and h_drift < 1e-10 and closure < 1e-9
    energy_match = energy_recompute_error < 1e-12
    per_particle_maximum = np.max(np.asarray(per_particle_force_errors), axis=0)
    acceleration_match = max(acceleration_errors) < 1e-12 and float(np.max(per_particle_maximum)) < 1e-12
    return {'status':'PASS' if numerical_pass and energy_match and acceleration_match else 'FAIL',
            'archive':str(path), 'hdf5_audit':audit, 'spec':spec,
            'checks':metrics, 'maximum_relative_energy_recomputation_error':float(energy_recompute_error),
            'maximum_relative_acceleration_recomputation_error':max(acceleration_errors),
            'maximum_relative_acceleration_error_per_particle':float(np.max(per_particle_maximum)),
            'per_particle_acceleration_checks':[
                {'particle_id':int(particle_ids[i]), 'maximum_relative_force_error':float(per_particle_maximum[i])}
                for i in range(len(mass))],
            'snapshot_count':len(pos), 'diagnostic_count':len(diag_time),
            'thresholds':{'direct_energy_drift':1e-3,'angular_momentum_drift':1e-10,
                'massless_specific_energy_drift':1e-10,'circular_orbit_position_error':1e-9,
                'recomputed_energy_error':1e-12,'recomputed_acceleration_error':1e-12},
            'scope':'Small-run numerical and archive checks only; no physical or particle-number convergence claim.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    args=parser.parse_args()
    result=verify(args.archive)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS' else 1

if __name__=='__main__':
    raise SystemExit(main())
