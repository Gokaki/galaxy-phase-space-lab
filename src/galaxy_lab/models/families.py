"""Model families, unit conversions and local algorithm recommendations from disks to cosmological scales."""
from __future__ import annotations
from dataclasses import asdict, dataclass
from enum import Enum
import math
from numbers import Integral
import numpy as np
from galaxy_lab.units.system import UnitSystem
LENGTH_TO_KPC = {'AU': 1.0 / 206264806.24709636, 'pc': 0.001, 'kpc': 1.0, 'Mpc': 1000.0}
MASS_TO_MSUN = {'Mearth': 3.0034893488507934e-06, 'Mjupiter': 0.000954594264926739, 'Msun': 1.0}
TIME_TO_MYR = {'yr': 1e-06, 'kyr': 0.001, 'Myr': 1.0, 'Gyr': 1000.0}

class ModelFamily(str, Enum):
    """Four model families selectable by users."""
    PROTOPLANETARY_DISK = 'protoplanetary_disk'
    ISOLATED_GALAXY = 'isolated_galaxy'
    GROUP_CLUSTER = 'group_cluster'
    COSMOLOGICAL_BOX = 'cosmological_box'

@dataclass(frozen=True)
class FamilyProfile:
    """Describe the currently supported physical scope of each model family."""
    family: ModelFamily
    title_cn: str
    purpose_cn: str
    default_length: float
    default_length_unit: str
    default_mass: float
    default_mass_unit: str
    default_duration: float
    default_duration_unit: str
    default_particles: int
    initial_condition_path: str
    local_solver_path: str
    implemented_physics: tuple[str, ...]
    explicitly_missing_physics: tuple[str, ...]
FAMILY_PROFILES: dict[ModelFamily, FamilyProfile] = {ModelFamily.PROTOPLANETARY_DISK: FamilyProfile(family=ModelFamily.PROTOPLANETARY_DISK, title_cn='Protoplanetary disk dynamics', purpose_cn='Study long-term orbits, particle-disk structure and optional collisionless self-gravity in a central potential.', default_length=100.0, default_length_unit='AU', default_mass=1.0, default_mass_unit='Msun', default_duration=1.0, default_duration_unit='Myr', default_particles=20000, initial_condition_path='Analytic orbital distributions and Toomre/velocity-dispersion prechecks; dedicated disk DFs are planned', local_solver_path='REBOUND WHFast (non-self-gravitating test particles) or leapfrog+Tree (collisionless self-gravity)', implemented_physics=('Newtonian gravity', 'Central potential', 'Collisionless particles', 'Open/periodic boundary planning'), explicitly_missing_physics=('Gas hydrodynamics', 'Viscosity', 'Radiative transfer', 'Dust-gas drag', 'Chemistry')), ModelFamily.ISOLATED_GALAXY: FamilyProfile(family=ModelFamily.ISOLATED_GALAXY, title_cn='Long-term isolated galaxy evolution', purpose_cn='Construct equilibrium stellar/dark-matter initial conditions and track phase-space structure over time.', default_length=20.0, default_length_unit='kpc', default_mass=100000000000.0, default_mass_unit='Msun', default_duration=5.0, default_duration_unit='Gyr', default_particles=100000, initial_condition_path='AGAMA distribution functions/self-consistent potential iteration and finite-N sampling', local_solver_path='REBOUND compensated Direct (small-N reference) and Barnes-Hut Tree (production exploration)', implemented_physics=('Newtonian gravity', 'Collisionless multicomponent particles', 'AGAMA equilibrium initial conditions', 'Open boundaries'), explicitly_missing_physics=('Gas hydrodynamics', 'Star formation', 'Feedback', 'Radiative transfer', 'Chemical evolution')), ModelFamily.GROUP_CLUSTER: FamilyProfile(family=ModelFamily.GROUP_CLUSTER, title_cn='Galaxy groups and clusters', purpose_cn='Study multi-halo orbits, mergers, tidal stripping and collisionless structure on larger scales.', default_length=2.0, default_length_unit='Mpc', default_mass=1000000000000000.0, default_mass_unit='Msun', default_duration=10.0, default_duration_unit='Gyr', default_particles=200000, initial_condition_path='AGAMA equilibrium halo/galaxy models with orbital assembly; center-of-mass and virial prechecks are required', local_solver_path='REBOUND Tree for local moderate-N collisionless exploration; use GADGET-4 at larger scales', implemented_physics=('Newtonian gravity', 'Collisionless multiple halos', 'Open boundaries', 'Tidal and merger diagnostics'), explicitly_missing_physics=('Intracluster gas hydrodynamics', 'Cooling', 'AGN feedback', 'Cosmological expansion')), ModelFamily.COSMOLOGICAL_BOX: FamilyProfile(family=ModelFamily.COSMOLOGICAL_BOX, title_cn='Cosmological periodic box', purpose_cn='Plan comoving coordinates, periodic boundaries and large-scale structure; currently generates external run plans only.', default_length=100.0, default_length_unit='Mpc', default_mass=1e+16, default_mass_unit='Msun', default_duration=13.8, default_duration_unit='Gyr', default_particles=1000000, initial_condition_path='External cosmological initial-condition generator, power spectrum and transfer function; not implemented locally', local_solver_path='External GADGET-4 TreePM/FMM-PM path; the current Panel interface only plans configuration and archives', implemented_physics=('Configuration planning', 'Units and resource budgets', 'External GADGET-4 path'), explicitly_missing_physics=('Local comoving integration', 'Power-spectrum initial-condition generation', 'TreePM production backend', 'SPH'))}

@dataclass(frozen=True)
class ModelFamilyRequest:
    """A requested model plan at a specified scale."""
    family: ModelFamily
    characteristic_length: float
    length_unit: str
    total_mass: float
    mass_unit: str
    duration: float
    duration_unit: str
    n_particles: int
    self_gravity: bool = True
    periodic: bool = False
    hydrodynamics: bool = False

    def __post_init__(self) -> None:
        """Reject invalid units, nonfinite scales and nongenuine integer particle counts before recommending algorithms."""
        if not isinstance(self.family, ModelFamily):
            raise ValueError('family must be ModelFamily.')
        if self.length_unit not in LENGTH_TO_KPC:
            raise ValueError(f'Unsupported length unit {self.length_unit}。')
        if self.mass_unit not in MASS_TO_MSUN:
            raise ValueError(f'Unsupported mass unit {self.mass_unit}。')
        if self.duration_unit not in TIME_TO_MYR:
            raise ValueError(f'Unsupported time unit {self.duration_unit}。')
        for name, value in (('characteristic_length', self.characteristic_length), ('total_mass', self.total_mass), ('duration', self.duration)):
            if not math.isfinite(float(value)) or float(value) <= 0.0:
                raise ValueError(f'{name} must be finite and positive.')
        if isinstance(self.n_particles, (bool, np.bool_)) or not isinstance(self.n_particles, Integral) or int(self.n_particles) <= 0:
            raise ValueError('n_particles must be a genuine positive integer.')
        if not isinstance(self.self_gravity, (bool, np.bool_)) or not isinstance(self.periodic, (bool, np.bool_)) or (not isinstance(self.hydrodynamics, (bool, np.bool_))):
            raise ValueError('Physics switches must be boolean.')

    @property
    def length_kpc(self) -> float:
        """Convert the requested length into the kernel's kpc units."""
        return float(self.characteristic_length) * LENGTH_TO_KPC[self.length_unit]

    @property
    def mass_msun(self) -> float:
        """Convert the requested mass into the kernel's solar-mass units."""
        return float(self.total_mass) * MASS_TO_MSUN[self.mass_unit]

    @property
    def duration_myr(self) -> float:
        """Convert the requested evolution duration into Myr."""
        return float(self.duration) * TIME_TO_MYR[self.duration_unit]

@dataclass(frozen=True)
class AlgorithmRecommendation:
    """Traceable recommendations based on scale, physics and an M5 24GB resource budget."""
    family: ModelFamily
    backend: str
    gravity_solver: str
    integrator: str
    boundary: str
    initial_conditions: str
    feasibility: str
    dynamical_time_myr: float
    requested_dynamical_times: float
    state_mib: float
    estimated_working_mib_low: float
    estimated_working_mib_high: float
    warnings: tuple[str, ...]

    def as_serializable_dict(self) -> dict[str, object]:
        """Produce a plain dictionary suitable for JSON/HDF5 provenance."""
        payload = asdict(self)
        payload['family'] = self.family.value
        return payload

def dynamical_time_myr(length_kpc: float, mass_msun: float) -> float:
    """Estimate the characteristic dynamical time using sqrt(R^3/GM)."""
    units = UnitSystem()
    internal_time = math.sqrt(float(length_kpc) ** 3 / (units.G * float(mass_msun)))
    return units.internal_to_myr(internal_time)

def recommend_algorithm(request: ModelFamilyRequest) -> AlgorithmRecommendation:
    """Recommend conservative local paths and distinguish planned from implemented physics."""
    profile = FAMILY_PROFILES[request.family]
    particle_count = int(request.n_particles)
    state_mib = particle_count * 68.0 / 1024.0 ** 2
    working_low = particle_count * 180.0 / 1024.0 ** 2
    working_high = particle_count * 420.0 / 1024.0 ** 2
    characteristic_time = dynamical_time_myr(request.length_kpc, request.mass_msun)
    requested_times = request.duration_myr / characteristic_time
    warnings: list[str] = []
    feasibility = 'local_supported'
    boundary = 'periodic' if request.periodic else 'open'
    if request.family is ModelFamily.PROTOPLANETARY_DISK:
        backend = 'REBOUND'
        initial_conditions = profile.initial_condition_path
        if request.self_gravity:
            gravity_solver = 'compensated direct' if particle_count <= 4096 else 'Barnes-Hut tree'
            integrator = 'leapfrog'
            if particle_count > 4096:
                warnings.append('The disk Tree boundary ledger is incomplete; only planning is available, not production runs.')
                feasibility = 'planned_not_implemented'
        else:
            gravity_solver = 'central gravity / test particles'
            integrator = 'WHFast (only after central-mass hierarchy and timestep validation)'
        if request.periodic:
            warnings.append('A whole-disk model should generally not use an ordinary periodic box; a shearing sheet requires a separate model family.')
            feasibility = 'planned_not_implemented'
    elif request.family is ModelFamily.ISOLATED_GALAXY:
        backend = 'AGAMA initial conditions + REBOUND'
        initial_conditions = profile.initial_condition_path
        gravity_solver = 'compensated direct reference' if particle_count <= 2048 else 'Barnes-Hut tree'
        integrator = 'leapfrog'
        if request.periodic:
            warnings.append('The isolated-galaxy production path has only validated open boundaries.')
            feasibility = 'planned_not_implemented'
    elif request.family is ModelFamily.GROUP_CLUSTER:
        backend = 'AGAMA assembly + REBOUND exploratory' if particle_count <= 200000 else 'external GADGET-4'
        initial_conditions = profile.initial_condition_path
        gravity_solver = 'Barnes-Hut tree' if particle_count <= 200000 else 'TreePM/FMM-PM'
        integrator = 'leapfrog / external hierarchical timestep'
        if particle_count > 200000:
            warnings.append('The local exploration threshold is exceeded; perform scaling tests before choosing local execution.')
            feasibility = 'external_or_benchmark_first'
        if request.periodic:
            warnings.append('Periodic clusters require cosmological boundary conditions; use the external TreePM path.')
            feasibility = 'external_required'
    else:
        backend = 'external GADGET-4'
        initial_conditions = profile.initial_condition_path
        gravity_solver = 'TreePM/FMM-PM'
        integrator = 'GADGET-4 hierarchical timestep'
        boundary = 'periodic comoving' if request.periodic else 'vacuum/comoving external configuration'
        feasibility = 'external_required'
        warnings.append('The local laboratory has not implemented comoving coordinates, cosmological initial conditions or TreePM.')
    if request.hydrodynamics:
        warnings.append('Production backends support collisionless particles; fluid requests require external SPH/grid backends.')
        feasibility = 'external_required'
    if working_high > 12000.0:
        warnings.append('Conservative working-set estimate exceeds 12 GiB; reduce particle count or use an external machine.')
        feasibility = 'external_required'
    if requested_times > 1000.0:
        warnings.append('Requests exceeding 1000 dynamical times require a short-run drift and relaxation convergence matrix first.')
    if particle_count > 2048 and request.self_gravity:
        warnings.append('Production Tree results require small-N Direct references and opening-angle convergence evidence.')
    return AlgorithmRecommendation(family=request.family, backend=backend, gravity_solver=gravity_solver, integrator=integrator, boundary=boundary, initial_conditions=initial_conditions, feasibility=feasibility, dynamical_time_myr=characteristic_time, requested_dynamical_times=requested_times, state_mib=state_mib, estimated_working_mib_low=working_low, estimated_working_mib_high=working_high, warnings=tuple(warnings))

def default_request(family: ModelFamily) -> ModelFamilyRequest:
    """Generate shared GUI/validator defaults from the single model-family registry."""
    profile = FAMILY_PROFILES[family]
    return ModelFamilyRequest(family=family, characteristic_length=profile.default_length, length_unit=profile.default_length_unit, total_mass=profile.default_mass, mass_unit=profile.default_mass_unit, duration=profile.default_duration, duration_unit=profile.default_duration_unit, n_particles=profile.default_particles, self_gravity=True, periodic=family is ModelFamily.COSMOLOGICAL_BOX, hydrodynamics=False)
