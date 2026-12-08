import numpy as np
from .base import InitialConditionBackend, ParticleState

class AgamaBackend(InitialConditionBackend):
    """Thin adapter: AGAMA owns equilibrium DF sampling, not the GUI."""

    def __init__(self):
        try:
            import agama
        except ImportError as exc:
            raise RuntimeError('AGAMA is required for equilibrium initial conditions') from exc
        self.agama = agama
        agama.setUnits(length=1, velocity=1, mass=1)

    def potential(self, component):
        return self.agama.Potential(type='Dehnen', gamma=1, mass=component.mass_msun, scaleRadius=component.scale_radius_kpc)

    def sample_hernquist(self, component, seed: int) -> ParticleState:
        np.random.seed(seed)
        self.agama.setRandomSeed(seed)
        potential = self.potential(component)
        df = self.agama.DistributionFunction(type='QuasiSpherical', potential=potential, density=potential)
        phase, masses = self.agama.GalaxyModel(potential, df).sample(component.n_particles)
        phase = np.asarray(phase, dtype=float)
        masses = np.asarray(masses, dtype=float).reshape(-1)
        n = len(masses)
        total_mass = masses.sum()
        center_velocity = np.sum(phase[:, 3:] * masses[:, None], axis=0) / total_mass
        phase[:, 3:] -= center_velocity
        return ParticleState(phase[:, :3], phase[:, 3:], masses, np.arange(n, dtype=np.int64), np.zeros(n, dtype=np.int32))

    def acceleration(self, component, position):
        return np.asarray(self.potential(component).force(position), dtype=float)
