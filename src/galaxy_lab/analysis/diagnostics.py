import numpy as np

def summarize(state, total_energy=None):
    m = state.mass[:, None]
    total_mass = float(state.mass.sum())
    momentum = (m * state.velocity).sum(axis=0)
    angular = np.cross(state.position, m * state.velocity).sum(axis=0)
    kinetic = float((0.5 * m[:, 0] * (state.velocity ** 2).sum(axis=1)).sum())
    return {'total_mass': total_mass, 'center_of_mass': (m * state.position).sum(axis=0) / total_mass, 'momentum': momentum, 'angular_momentum': angular, 'kinetic_energy': kinetic, 'total_energy': total_energy}
