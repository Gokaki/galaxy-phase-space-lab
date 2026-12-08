from abc import ABC, abstractmethod
from dataclasses import dataclass
import numpy as np

@dataclass
class ParticleState:
    position: np.ndarray
    velocity: np.ndarray
    mass: np.ndarray
    particle_id: np.ndarray
    component_id: np.ndarray

    def __post_init__(self) -> None:
        source_particle_id = np.asarray(self.particle_id)
        source_component_id = np.asarray(self.component_id)
        if source_particle_id.dtype.kind not in 'iu' or source_particle_id.dtype.kind == 'b':
            raise ValueError('particle_id must be an integer array; float and boolean conversion is forbidden')
        if source_component_id.dtype.kind not in 'iu' or source_component_id.dtype.kind == 'b':
            raise ValueError('component_id must be an integer array; float and boolean conversion is forbidden')
        self.position = np.array(self.position, dtype=np.float64, order='C', copy=True)
        self.velocity = np.array(self.velocity, dtype=np.float64, order='C', copy=True)
        self.mass = np.array(self.mass, dtype=np.float64, order='C', copy=True)
        self.particle_id = np.array(self.particle_id, dtype=np.int64, order='C', copy=True)
        self.component_id = np.array(self.component_id, dtype=np.int32, order='C', copy=True)
        if self.position.ndim != 2 or self.position.shape[1:] != (3,):
            raise ValueError('position must have shape=(N, 3).')
        particle_count = int(self.position.shape[0])
        if particle_count <= 0:
            raise ValueError('ParticleState requires at least one particle.')
        if self.velocity.shape != (particle_count, 3):
            raise ValueError('velocity and position must both have shape=(N, 3).')
        if self.mass.shape != (particle_count,) or self.particle_id.shape != (particle_count,) or self.component_id.shape != (particle_count,):
            raise ValueError('mass, particle_id and component_id must have shape=(N,).')
        if not np.isfinite(self.position).all() or not np.isfinite(self.velocity).all() or (not np.isfinite(self.mass).all()):
            raise ValueError('ParticleState positions, velocities and masses must all be finite.')
        if np.any(self.mass < 0.0):
            raise ValueError('ParticleState masses must be nonnegative.')
        if np.unique(self.particle_id).size != particle_count:
            raise ValueError('particle_id must be unique.')
        if np.any(self.component_id < 0):
            raise ValueError('component_id must be nonnegative.')

class InitialConditionBackend(ABC):

    @abstractmethod
    def sample_hernquist(self, component, seed: int) -> ParticleState:
        ...

class EvolutionBackend(ABC):

    @abstractmethod
    def initialize(self, state: ParticleState, spec, units):
        ...

    @abstractmethod
    def integrate_to(self, time_internal: float):
        ...

    @abstractmethod
    def snapshot(self) -> ParticleState:
        ...
