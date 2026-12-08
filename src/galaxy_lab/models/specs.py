from dataclasses import asdict, dataclass, field
import math
from numbers import Integral

@dataclass(frozen=True)
class HernquistComponent:
    name: str
    mass_msun: float
    scale_radius_kpc: float
    n_particles: int
    live: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError('Hernquist component name must be a nonempty string.')
        if not math.isfinite(float(self.mass_msun)) or float(self.mass_msun) <= 0.0:
            raise ValueError('Hernquist component mass must be finite and positive.')
        if not math.isfinite(float(self.scale_radius_kpc)) or float(self.scale_radius_kpc) <= 0.0:
            raise ValueError('Hernquist scale radius must be finite and positive.')
        if isinstance(self.n_particles, bool) or not isinstance(self.n_particles, Integral) or int(self.n_particles) <= 0:
            raise ValueError('Hernquist particle count must be a positive integer.')
        if not isinstance(self.live, bool):
            raise ValueError('Hernquist live must be boolean.')

@dataclass(frozen=True)
class SimulationSpec:
    components: tuple[HernquistComponent, ...]
    dt_myr: float
    duration_myr: float
    softening_kpc: float
    output_every_steps: int = 10
    seed: int = 42
    gravity: str = 'direct'
    metadata: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.components, tuple) or not self.components:
            raise ValueError('SimulationSpec.components must be a nonempty tuple.')
        if not all((isinstance(component, HernquistComponent) for component in self.components)):
            raise ValueError('SimulationSpec currently accepts only HernquistComponent.')
        component_names = [component.name for component in self.components]
        if len(set(component_names)) != len(component_names):
            raise ValueError('SimulationSpec component names must be unique.')
        if not math.isfinite(float(self.dt_myr)) or float(self.dt_myr) <= 0.0:
            raise ValueError('dt_myr must be finite and positive.')
        if not math.isfinite(float(self.duration_myr)) or float(self.duration_myr) <= 0.0:
            raise ValueError('duration_myr must be finite and positive.')
        if not math.isfinite(float(self.softening_kpc)) or float(self.softening_kpc) < 0.0:
            raise ValueError('softening_kpc must be finite and nonnegative.')
        if isinstance(self.output_every_steps, bool) or not isinstance(self.output_every_steps, Integral) or int(self.output_every_steps) <= 0:
            raise ValueError('output_every_steps must be a positive integer.')
        if isinstance(self.seed, bool) or not isinstance(self.seed, Integral) or int(self.seed) < 0:
            raise ValueError('seed must be a nonnegative integer.')
        if self.gravity not in {'direct', 'tree'}:
            raise ValueError("gravity must be 'direct' or 'tree'.")
        if not isinstance(self.metadata, dict):
            raise ValueError('metadata must be a dictionary.')

    def to_dict(self) -> dict:
        return asdict(self)
