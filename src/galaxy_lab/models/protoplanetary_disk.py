"""Collisionless central-mass-dominated disk initial conditions and their applicability limits."""
from __future__ import annotations
from dataclasses import asdict, dataclass
import math
from numbers import Integral
import numpy as np
from galaxy_lab.backends.base import ParticleState
from galaxy_lab.models.families import LENGTH_TO_KPC
from galaxy_lab.units.system import UnitSystem

@dataclass(frozen=True)
class ProtoplanetaryDiskSpec:
    """Specify a cold, thin, central-potential-dominated particle disk supported by this implementation."""
    central_mass_msun: float = 1.0
    disk_mass_msun: float = 0.0001
    n_particles: int = 1000
    inner_radius_au: float = 10.0
    outer_radius_au: float = 100.0
    surface_density_power: float = 1.0
    self_gravity: bool = False
    softening_au: float = 0.0
    steps_per_inner_orbit: int = 40
    seed: int = 42
    radial_profile: str = 'power_law'
    taper_gamma: float = 1.0
    characteristic_radius_au: float = 35.0

    def __post_init__(self) -> None:
        """Reject requests outside the cold-disk approximation or numerical limits."""
        positive_values = {'central_mass_msun': self.central_mass_msun, 'inner_radius_au': self.inner_radius_au, 'outer_radius_au': self.outer_radius_au}
        for name, value in positive_values.items():
            if not math.isfinite(float(value)) or float(value) <= 0.0:
                raise ValueError(f'{name} must be finite and positive.')
        if float(self.outer_radius_au) <= float(self.inner_radius_au):
            raise ValueError('outer_radius_au must exceed inner_radius_au.')
        if not math.isfinite(float(self.disk_mass_msun)) or float(self.disk_mass_msun) < 0.0:
            raise ValueError('disk_mass_msun must be finite and nonnegative.')
        if not math.isfinite(float(self.softening_au)) or float(self.softening_au) < 0.0:
            raise ValueError('softening_au must be finite and nonnegative.')
        if not math.isfinite(float(self.surface_density_power)) or not 0.0 <= float(self.surface_density_power) <= 2.5:
            raise ValueError('surface_density_power must currently lie in [0, 2.5].')
        if self.radial_profile not in {'power_law', 'tapered_similarity'}:
            raise ValueError('radial_profile must be power_law or tapered_similarity.')
        if not math.isfinite(float(self.taper_gamma)) or not 0.0 <= float(self.taper_gamma) < 2.0:
            raise ValueError('taper_gamma must lie in [0, 2), so q=2-gamma remains positive.')
        if not math.isfinite(float(self.characteristic_radius_au)) or float(self.characteristic_radius_au) <= 0.0:
            raise ValueError('characteristic_radius_au must be finite and positive.')
        if isinstance(self.n_particles, (bool, np.bool_)) or not isinstance(self.n_particles, Integral) or int(self.n_particles) <= 0:
            raise ValueError('n_particles must be a genuine positive integer.')
        if isinstance(self.steps_per_inner_orbit, (bool, np.bool_)) or not isinstance(self.steps_per_inner_orbit, Integral) or int(self.steps_per_inner_orbit) < 20:
            raise ValueError('steps_per_inner_orbit must be an integer of at least 20.')
        if isinstance(self.seed, (bool, np.bool_)) or not isinstance(self.seed, Integral) or int(self.seed) < 0:
            raise ValueError('seed must be a nonnegative integer.')
        if not isinstance(self.self_gravity, (bool, np.bool_)):
            raise ValueError('self_gravity must be boolean.')
        if self.self_gravity and float(self.disk_mass_msun) <= 0.0:
            raise ValueError('disk_mass_msun must be positive when self-gravity is enabled.')
        if self.self_gravity and float(self.disk_mass_msun) / float(self.central_mass_msun) > 0.01:
            raise ValueError('The current cold Kepler initial conditions are validated only up to a disk/star mass ratio of 0.01; heavier disks require dedicated self-consistent DFs.')

    @property
    def inner_radius_kpc(self) -> float:
        """Convert the inner radius to canonical length units."""
        return float(self.inner_radius_au) * LENGTH_TO_KPC['AU']

    @property
    def outer_radius_kpc(self) -> float:
        """Convert the outer radius to canonical length units."""
        return float(self.outer_radius_au) * LENGTH_TO_KPC['AU']

    @property
    def softening_kpc(self) -> float:
        """Convert the softening length to canonical length units."""
        return float(self.softening_au) * LENGTH_TO_KPC['AU']

    @property
    def characteristic_radius_kpc(self) -> float:
        """Convert the self-similar disk characteristic radius Rc to canonical kpc."""
        return float(self.characteristic_radius_au) * LENGTH_TO_KPC['AU']

    @property
    def inner_orbit_period_myr(self) -> float:
        """Compute the Kepler period at the inner edge in the central mass potential."""
        units = UnitSystem()
        period_internal = 2.0 * math.pi * math.sqrt(self.inner_radius_kpc ** 3 / (units.G * float(self.central_mass_msun)))
        return units.internal_to_myr(period_internal)

    @property
    def dt_myr(self) -> float:
        """Define the symplectic timestep by a fixed number of steps per inner orbit."""
        return self.inner_orbit_period_myr / int(self.steps_per_inner_orbit)

    def metadata(self) -> dict[str, object]:
        """Return traceable configuration including derived units."""
        payload = asdict(self)
        payload.update({'inner_radius_kpc': self.inner_radius_kpc, 'outer_radius_kpc': self.outer_radius_kpc, 'softening_kpc': self.softening_kpc, 'inner_orbit_period_myr': self.inner_orbit_period_myr, 'dt_myr': self.dt_myr})
        return payload

def radial_cdf(radius_kpc: np.ndarray, spec: ProtoplanetaryDiskSpec) -> np.ndarray:
    """Compute the truncated analytic radial CDF for the selected surface-density family."""
    radius = np.asarray(radius_kpc, dtype=np.float64)
    inner = spec.inner_radius_kpc
    outer = spec.outer_radius_kpc
    if spec.radial_profile == 'power_law':
        exponent = 2.0 - float(spec.surface_density_power)
        if abs(exponent) < 1e-12:
            values = np.log(radius / inner) / math.log(outer / inner)
        else:
            values = (radius ** exponent - inner ** exponent) / (outer ** exponent - inner ** exponent)
    else:
        exponent = 2.0 - float(spec.taper_gamma)
        characteristic = spec.characteristic_radius_kpc
        inner_survival = math.exp(-(inner / characteristic) ** exponent)
        outer_survival = math.exp(-(outer / characteristic) ** exponent)
        radius_survival = np.exp(-(radius / characteristic) ** exponent)
        values = (inner_survival - radius_survival) / (inner_survival - outer_survival)
    return np.clip(values, 0.0, 1.0)

def surface_density_msun_per_kpc2(radius_kpc: np.ndarray, spec: ProtoplanetaryDiskSpec) -> np.ndarray:
    """Return surface mass density normalized exactly to disk_mass_msun."""
    radius = np.asarray(radius_kpc, dtype=np.float64)
    values = np.zeros_like(radius)
    inside = (radius >= spec.inner_radius_kpc) & (radius <= spec.outer_radius_kpc)
    if not np.any(inside) or float(spec.disk_mass_msun) == 0.0:
        return values
    selected = radius[inside]
    if spec.radial_profile == 'power_law':
        power = float(spec.surface_density_power)
        exponent = 2.0 - power
        if abs(exponent) < 1e-12:
            radial_integral = math.log(spec.outer_radius_kpc / spec.inner_radius_kpc)
        else:
            radial_integral = (spec.outer_radius_kpc ** exponent - spec.inner_radius_kpc ** exponent) / exponent
        amplitude = float(spec.disk_mass_msun) / (2.0 * math.pi * radial_integral)
        values[inside] = amplitude * selected ** (-power)
    else:
        gamma = float(spec.taper_gamma)
        exponent = 2.0 - gamma
        characteristic = spec.characteristic_radius_kpc
        inner_survival = math.exp(-(spec.inner_radius_kpc / characteristic) ** exponent)
        outer_survival = math.exp(-(spec.outer_radius_kpc / characteristic) ** exponent)
        radial_integral = characteristic ** 2 * (inner_survival - outer_survival) / exponent
        amplitude = float(spec.disk_mass_msun) / (2.0 * math.pi * radial_integral)
        x = selected / characteristic
        values[inside] = amplitude * x ** (-gamma) * np.exp(-x ** exponent)
    return values

def sample_cold_keplerian_disk(spec: ProtoplanetaryDiskSpec) -> ParticleState:
    """Sample a cold thin disk and shift exactly to the total center-of-mass frame when the disk has mass."""
    units = UnitSystem()
    generator = np.random.default_rng(int(spec.seed))
    uniforms = generator.random(int(spec.n_particles))
    if spec.radial_profile == 'power_law':
        exponent = 2.0 - float(spec.surface_density_power)
        if abs(exponent) < 1e-12:
            radii = spec.inner_radius_kpc * (spec.outer_radius_kpc / spec.inner_radius_kpc) ** uniforms
        else:
            radii = (spec.inner_radius_kpc ** exponent + uniforms * (spec.outer_radius_kpc ** exponent - spec.inner_radius_kpc ** exponent)) ** (1.0 / exponent)
    else:
        exponent = 2.0 - float(spec.taper_gamma)
        characteristic = spec.characteristic_radius_kpc
        inner_survival = math.exp(-(spec.inner_radius_kpc / characteristic) ** exponent)
        outer_survival = math.exp(-(spec.outer_radius_kpc / characteristic) ** exponent)
        sampled_survival = inner_survival - uniforms * (inner_survival - outer_survival)
        radii = characteristic * (-np.log(sampled_survival)) ** (1.0 / exponent)
    azimuth = generator.uniform(0.0, 2.0 * math.pi, int(spec.n_particles))
    disk_position = np.column_stack((radii * np.cos(azimuth), radii * np.sin(azimuth), np.zeros_like(radii)))
    circular_speed = np.sqrt(units.G * float(spec.central_mass_msun) / radii)
    disk_velocity = np.column_stack((-circular_speed * np.sin(azimuth), circular_speed * np.cos(azimuth), np.zeros_like(radii)))
    position = np.vstack((np.zeros((1, 3), dtype=np.float64), disk_position))
    velocity = np.vstack((np.zeros((1, 3), dtype=np.float64), disk_velocity))
    disk_particle_mass = float(spec.disk_mass_msun) / int(spec.n_particles) if spec.self_gravity else 0.0
    mass = np.concatenate((np.array([float(spec.central_mass_msun)]), np.full(int(spec.n_particles), disk_particle_mass)))
    if spec.self_gravity:
        center_of_mass = np.sum(position * mass[:, None], axis=0) / np.sum(mass)
        center_velocity = np.sum(velocity * mass[:, None], axis=0) / np.sum(mass)
        position -= center_of_mass
        velocity -= center_velocity
    particle_id = np.arange(int(spec.n_particles) + 1, dtype=np.int64)
    component_id = np.concatenate((np.array([0], dtype=np.int32), np.ones(int(spec.n_particles), dtype=np.int32)))
    return ParticleState(position, velocity, mass, particle_id, component_id)
