from ctypes import byref
from pathlib import Path
import numpy as np
from .base import EvolutionBackend, ParticleState

class ReboundBackend(EvolutionBackend):
    """V1 Direct backend. Tree remains blocked until escape accounting exists."""

    def initialize(self, state, spec, units):
        if spec.gravity != 'direct':
            raise NotImplementedError('Tree is disabled until root-box escape accounting is implemented')
        try:
            import rebound
        except ImportError as exc:
            raise RuntimeError('Install the simulation extra to use REBOUND') from exc
        sim = rebound.Simulation()
        self.rebound = rebound
        sim.G = units.G
        sim.integrator = 'leapfrog'
        sim.gravity = 'basic'
        sim.dt = units.myr_to_internal(spec.dt_myr)
        sim.softening = spec.softening_kpc
        for i in range(len(state.mass)):
            sim.add(m=float(state.mass[i]), x=float(state.position[i, 0]), y=float(state.position[i, 1]), z=float(state.position[i, 2]), vx=float(state.velocity[i, 0]), vy=float(state.velocity[i, 1]), vz=float(state.velocity[i, 2]))
        self.sim = sim
        self.particle_id = state.particle_id.copy()
        self.component_id = state.component_id.copy()
        return self

    def integrate_to(self, time_internal):
        self.sim.integrate(time_internal, exact_finish_time=1)

    def snapshot(self):
        p = self.sim.particles
        pos = np.array([[q.x, q.y, q.z] for q in p])
        vel = np.array([[q.vx, q.vy, q.vz] for q in p])
        mass = np.array([q.m for q in p])
        return ParticleState(pos, vel, mass, self.particle_id.copy(), self.component_id.copy())

    def accelerations(self):
        """Return accelerations produced by the configured REBOUND backend."""
        self.rebound.clibrebound.reb_simulation_update_acceleration(byref(self.sim))
        return np.array([[q.ax, q.ay, q.az] for q in self.sim.particles], dtype=float)

    def energy(self):
        self.sim.synchronize()
        position = np.array([[q.x, q.y, q.z] for q in self.sim.particles], dtype=float)
        velocity = np.array([[q.vx, q.vy, q.vz] for q in self.sim.particles], dtype=float)
        mass = np.array([q.m for q in self.sim.particles], dtype=float)
        kinetic = np.sum(0.5 * mass * np.sum(velocity * velocity, axis=1))
        potential = 0.0
        softening2 = float(self.sim.softening) ** 2
        for i in range(len(mass) - 1):
            displacement = position[i + 1:] - position[i]
            denominator = np.sqrt(np.sum(displacement * displacement, axis=1) + softening2)
            potential -= self.sim.G * mass[i] * np.sum(mass[i + 1:] / denominator)
        return float(kinetic + potential)

    def unsoftened_reference_energy(self):
        return float(self.sim.energy())

    def checkpoint(self, path):
        """Write a new Simulationarchive checkpoint; refuse existing targets."""
        checkpoint_path = Path(path)
        if checkpoint_path.exists() or checkpoint_path.is_symlink():
            raise FileExistsError(f'Checkpoint target already exists: {checkpoint_path}')
        checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        self.sim.save_to_file(str(checkpoint_path))
