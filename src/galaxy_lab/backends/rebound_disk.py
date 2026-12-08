"""Evolve a central-mass-dominated collisionless protoplanetary disk with REBOUND."""
from __future__ import annotations
from ctypes import byref
import math
from pathlib import Path
import numpy as np
import rebound
from galaxy_lab.backends.base import ParticleState
from galaxy_lab.models.protoplanetary_disk import ProtoplanetaryDiskSpec
from galaxy_lab.units.system import UnitSystem

class ReboundDiskBackend:
    """Restricted production backend for non-self-gravitating WHFast and small-N self-gravitating Direct leapfrog."""

    def initialize(self, state: ParticleState, spec: ProtoplanetaryDiskSpec) -> 'ReboundDiskBackend':
        """Load validated disk states into REBOUND; reject the unaudited Tree path."""
        expected_count = int(spec.n_particles) + 1
        if len(state.mass) != expected_count:
            raise ValueError(f'The disk state must contain one central star and {spec.n_particles} disk particles.')
        if spec.self_gravity and int(spec.n_particles) > 4096:
            raise NotImplementedError('The disk Tree boundary ledger is incomplete; self-gravitating production is limited to Direct with N<=4096.')
        self.spec = spec
        self.units = UnitSystem()
        simulation = rebound.Simulation()
        simulation.G = self.units.G
        simulation.integrator = 'leapfrog' if spec.self_gravity else 'whfast'
        simulation.gravity = 'basic'
        simulation.dt = self.units.myr_to_internal(spec.dt_myr)
        simulation.softening = spec.softening_kpc
        for index in range(expected_count):
            simulation.add(m=float(state.mass[index]), x=float(state.position[index, 0]), y=float(state.position[index, 1]), z=float(state.position[index, 2]), vx=float(state.velocity[index, 0]), vy=float(state.velocity[index, 1]), vz=float(state.velocity[index, 2]))
        simulation.move_to_com()
        self.sim = simulation
        self.particle_id = state.particle_id.copy()
        self.component_id = state.component_id.copy()
        return self

    def integrate_inner_orbits(self, orbit_count: float) -> None:
        """Integrate to the specified number of inner-edge orbital periods."""
        if not math.isfinite(float(orbit_count)) or float(orbit_count) < 0.0:
            raise ValueError('orbit_count must be finite and nonnegative.')
        target_myr = float(orbit_count) * self.spec.inner_orbit_period_myr
        self.sim.integrate(self.units.myr_to_internal(target_myr), exact_finish_time=1)

    def snapshot(self) -> ParticleState:
        """Copy the current REBOUND state into the shared particle representation."""
        particles = self.sim.particles
        position = np.array([[particle.x, particle.y, particle.z] for particle in particles], dtype=np.float64)
        velocity = np.array([[particle.vx, particle.vy, particle.vz] for particle in particles], dtype=np.float64)
        mass = np.array([particle.m for particle in particles], dtype=np.float64)
        return ParticleState(position, velocity, mass, self.particle_id.copy(), self.component_id.copy())

    def orbital_invariants(self) -> dict[str, np.ndarray]:
        """Compute each disk particle's radius, specific energy and specific angular momentum relative to the star."""
        state = self.snapshot()
        relative_position = state.position[1:] - state.position[0]
        relative_velocity = state.velocity[1:] - state.velocity[0]
        radius = np.linalg.norm(relative_position, axis=1)
        speed2 = np.sum(relative_velocity * relative_velocity, axis=1)
        specific_energy = 0.5 * speed2 - self.units.G * float(self.spec.central_mass_msun) / radius
        specific_angular_momentum = np.cross(relative_position, relative_velocity)
        return {'radius': radius, 'specific_energy': specific_energy, 'specific_angular_momentum': specific_angular_momentum}

    def total_softened_energy(self) -> float:
        """Compute total mechanical energy with REBOUND basic-gravity softening."""
        state = self.snapshot()
        kinetic = float(np.sum(0.5 * state.mass * np.sum(state.velocity * state.velocity, axis=1)))
        potential = 0.0
        softening2 = float(self.spec.softening_kpc) ** 2
        for index in range(len(state.mass) - 1):
            displacement = state.position[index + 1:] - state.position[index]
            denominator = np.sqrt(np.sum(displacement * displacement, axis=1) + softening2)
            potential -= self.units.G * state.mass[index] * float(np.sum(state.mass[index + 1:] / denominator))
        return kinetic + potential

    def energy_components(self) -> tuple[float, float, float]:
        """Return kinetic, potential and total energies with the actual softening."""
        state = self.snapshot()
        kinetic = float(np.sum(0.5 * state.mass * np.sum(state.velocity * state.velocity, axis=1)))
        potential = 0.0
        softening2 = float(self.spec.softening_kpc) ** 2
        for index in range(len(state.mass) - 1):
            displacement = state.position[index + 1:] - state.position[index]
            denominator = np.sqrt(np.sum(displacement * displacement, axis=1) + softening2)
            potential -= self.units.G * state.mass[index] * float(np.sum(state.mass[index + 1:] / denominator))
        return (kinetic, potential, kinetic + potential)

    def accelerations(self) -> np.ndarray:
        """Return the full inertial acceleration for the configured Newtonian model.

        WHFast's internal force refresh omits interactions already handled by
        its Kepler split (the 0--1 pair in Jacobi coordinates). Its particle
        acceleration fields therefore do not represent the full physical
        force. For the non-self-gravitating disk, evaluate the diagnostic
        directly from the current masses, positions, G and Plummer softening.
        This leaves WHFast's phase space and force-splitting state untouched.
        The cost is O(N * N_massive), with one massive star for this sampler.
        External forces and periodic images are outside this disk backend.
        """
        if not self.spec.self_gravity:
            state = self.snapshot()
            acceleration = np.zeros_like(state.position)
            softening2 = float(self.sim.softening) ** 2
            for source in np.flatnonzero(state.mass):
                displacement = state.position[source] - state.position
                distance2 = np.sum(displacement * displacement, axis=1) + softening2
                # Exclude self-force, including the zero-softening case.
                distance2[source] = np.inf
                if np.any(distance2 == 0.0):
                    raise ValueError('Unsoftened coincident particles have no finite Newtonian acceleration.')
                factor = float(self.sim.G) * state.mass[source] / (distance2 * np.sqrt(distance2))
                acceleration += displacement * factor[:, None]
            return acceleration
        rebound.clibrebound.reb_simulation_update_acceleration(byref(self.sim))
        return np.array([[particle.ax, particle.ay, particle.az] for particle in self.sim.particles], dtype=np.float64)

    def center_of_mass(self) -> np.ndarray:
        """Compute the mass center in the current inertial frame."""
        state = self.snapshot()
        return np.sum(state.position * state.mass[:, None], axis=0) / np.sum(state.mass)

    def total_angular_momentum(self) -> np.ndarray:
        """Compute total angular momentum in the inertial frame."""
        state = self.snapshot()
        return np.sum(np.cross(state.position, state.mass[:, None] * state.velocity), axis=0)

    def checkpoint(self, path: str | Path) -> None:
        """Write a new Simulationarchive checkpoint; refuse existing targets."""
        checkpoint_path = Path(path)
        if checkpoint_path.exists() or checkpoint_path.is_symlink():
            raise FileExistsError(f'Checkpoint target already exists: {checkpoint_path}')
        checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        self.sim.save_to_file(str(checkpoint_path))

    @classmethod
    def restore(cls, path: str | Path, spec: ProtoplanetaryDiskSpec, particle_id: np.ndarray, component_id: np.ndarray) -> 'ReboundDiskBackend':
        """Restore the integrator from Simulationarchive and restore project-maintained stable labels."""
        restored = cls()
        restored.spec = spec
        restored.units = UnitSystem()
        restored.sim = rebound.Simulation(str(Path(path)))
        expected_count = int(spec.n_particles) + 1
        restored.particle_id = np.array(particle_id, dtype=np.int64, order='C', copy=True)
        restored.component_id = np.array(component_id, dtype=np.int32, order='C', copy=True)
        if restored.sim.N != expected_count or restored.particle_id.shape != (expected_count,) or restored.component_id.shape != (expected_count,):
            raise ValueError('Checkpoint particle count does not match stable IDs/component labels.')
        return restored
