"""Test integration, gravity, continuous potentials and FFT Poisson solutions against independent analytic formulas."""
import argparse
from ctypes import byref
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import math
import platform
from pathlib import Path
import sys
import agama
import matplotlib.pyplot as plt
import numpy as np
import rebound
G_ASTRO = 4.30091727003628e-06
INTERNAL_TIME_TO_MYR = 977.7922216807892
TINY = np.finfo(float).tiny

@dataclass
class BenchmarkResult:
    name: str
    passed: bool
    summary_cn: str
    metrics: dict[str, float]
    thresholds: dict[str, float]
    series: dict[str, list[float]]

def _log_slope(step_sizes: np.ndarray, errors: np.ndarray) -> float:
    x = np.asarray(step_sizes, dtype=float)
    y = np.asarray(errors, dtype=float)
    y = np.maximum(y, TINY)
    return float(np.polyfit(np.log(x), np.log(y), 1)[0])

def _integrate_harmonic_oscillator(n_steps: int, omega: float=1.0) -> tuple[float, float, float]:
    total_time = 2.0 * math.pi / omega
    dt = total_time / int(n_steps)
    x = 1.0
    v = 0.0
    energy0 = 0.5 * v * v + 0.5 * omega * omega * x * x
    for _index in range(int(n_steps)):
        v += 0.5 * dt * (-omega * omega * x)
        x += dt * v
        v += 0.5 * dt * (-omega * omega * x)
    state_error = math.sqrt((x - 1.0) ** 2 + (v / omega) ** 2)
    energy = 0.5 * v * v + 0.5 * omega * omega * x * x
    energy_drift = abs(energy - energy0) / max(abs(energy0), TINY)
    return (dt, state_error, energy_drift)

def benchmark_harmonic_leapfrog() -> BenchmarkResult:
    step_counts = np.asarray([32, 64, 128, 256], dtype=int)
    rows = [_integrate_harmonic_oscillator(int(n_steps)) for n_steps in step_counts]
    dt = np.asarray([row[0] for row in rows], dtype=float)
    state_error = np.asarray([row[1] for row in rows], dtype=float)
    energy_drift = np.asarray([row[2] for row in rows], dtype=float)
    slope = _log_slope(dt, state_error)
    passed = bool(1.9 <= slope <= 2.1 and state_error[-1] < 0.001)
    return BenchmarkResult(name='harmonic_leapfrog_order', passed=passed, summary_cn='One-period harmonic-oscillator closure tests second-order global convergence of Kick-Drift-Kick leapfrog.', metrics={'observed_order': slope, 'finest_state_error': float(state_error[-1]), 'finest_energy_drift': float(energy_drift[-1])}, thresholds={'minimum_order': 1.9, 'maximum_order': 2.1, 'maximum_finest_state_error': 0.001}, series={'n_steps': step_counts.astype(float).tolist(), 'dt': dt.tolist(), 'state_error': state_error.tolist(), 'energy_drift': energy_drift.tolist()})

def _integrate_kepler_orbit(n_steps: int, eccentricity: float) -> tuple[float, float, float, float]:
    central_mass = 100000000.0
    semi_major_axis = 1.0
    mu = G_ASTRO * central_mass
    period = 2.0 * math.pi * math.sqrt(semi_major_axis ** 3 / mu)
    dt = period / int(n_steps)
    periapsis = semi_major_axis * (1.0 - eccentricity)
    periapsis_speed = math.sqrt(mu * (1.0 + eccentricity) / (semi_major_axis * (1.0 - eccentricity)))
    simulation = rebound.Simulation()
    simulation.G = G_ASTRO
    simulation.integrator = 'leapfrog'
    simulation.gravity = 'basic'
    simulation.dt = dt
    simulation.add(m=central_mass, x=0.0, y=0.0, z=0.0, vx=0.0, vy=0.0, vz=0.0)
    simulation.add(m=0.0, x=periapsis, y=0.0, z=0.0, vx=0.0, vy=periapsis_speed, vz=0.0)
    initial_state = np.asarray([periapsis, 0.0, 0.0, 0.0, periapsis_speed, 0.0], dtype=float)
    energy0 = 0.5 * periapsis_speed ** 2 - mu / periapsis
    angular0 = periapsis * periapsis_speed
    simulation.steps(int(n_steps))
    particle = simulation.particles[1]
    final_state = np.asarray([particle.x, particle.y, particle.z, particle.vx, particle.vy, particle.vz], dtype=float)
    position_error = np.linalg.norm(final_state[:3] - initial_state[:3]) / semi_major_axis
    velocity_error = np.linalg.norm(final_state[3:] - initial_state[3:]) / math.sqrt(mu / semi_major_axis)
    state_error = float(math.sqrt(position_error ** 2 + velocity_error ** 2))
    radius = float(np.linalg.norm(final_state[:3]))
    energy = 0.5 * float(np.dot(final_state[3:], final_state[3:])) - mu / radius
    energy_drift = abs(energy - energy0) / max(abs(energy0), TINY)
    angular = float(np.linalg.norm(np.cross(final_state[:3], final_state[3:])))
    angular_drift = abs(angular - angular0) / max(abs(angular0), TINY)
    return (dt, state_error, energy_drift, angular_drift)

def benchmark_kepler_orbit(eccentricity: float, name: str) -> BenchmarkResult:
    step_counts = np.asarray([128, 256, 512, 1024], dtype=int)
    rows = [_integrate_kepler_orbit(int(n_steps), eccentricity) for n_steps in step_counts]
    dt = np.asarray([row[0] for row in rows], dtype=float)
    state_error = np.asarray([row[1] for row in rows], dtype=float)
    energy_drift = np.asarray([row[2] for row in rows], dtype=float)
    angular_drift = np.asarray([row[3] for row in rows], dtype=float)
    slope = _log_slope(dt, state_error)
    passed = bool(1.8 <= slope <= 2.2 and state_error[-1] < 0.002 and (angular_drift[-1] < 1e-11))
    return BenchmarkResult(name=name, passed=passed, summary_cn=f'REBOUND leapfrog tests one-period closure and conservation of a Kepler orbit with eccentricity e={eccentricity:.2f}.', metrics={'observed_order': slope, 'finest_state_error': float(state_error[-1]), 'finest_energy_drift': float(energy_drift[-1]), 'finest_angular_drift': float(angular_drift[-1])}, thresholds={'minimum_order': 1.8, 'maximum_order': 2.2, 'maximum_finest_state_error': 0.002, 'maximum_finest_angular_drift': 1e-11}, series={'n_steps': step_counts.astype(float).tolist(), 'dt_internal': dt.tolist(), 'dt_myr': (dt * INTERNAL_TIME_TO_MYR).tolist(), 'state_error': state_error.tolist(), 'energy_drift': energy_drift.tolist(), 'angular_drift': angular_drift.tolist()})

def benchmark_rebound_point_mass_force() -> BenchmarkResult:
    central_mass = 100000000.0
    radii = np.logspace(-3.0, 3.0, 49)
    simulation = rebound.Simulation()
    simulation.G = G_ASTRO
    simulation.gravity = 'basic'
    simulation.add(m=central_mass, x=0.0, y=0.0, z=0.0)
    for radius in radii:
        simulation.add(m=0.0, x=float(radius), y=0.0, z=0.0)
    rebound.clibrebound.reb_simulation_update_acceleration(byref(simulation))
    measured = np.asarray([[particle.ax, particle.ay, particle.az] for particle in simulation.particles[1:]], dtype=float)
    analytic_magnitude = G_ASTRO * central_mass / radii ** 2
    analytic = np.column_stack((-analytic_magnitude, np.zeros_like(radii), np.zeros_like(radii)))
    relative_error = np.linalg.norm(measured - analytic, axis=1) / analytic_magnitude
    direction_cosine = np.sum(measured * analytic, axis=1) / (np.linalg.norm(measured, axis=1) * np.linalg.norm(analytic, axis=1))
    max_relative_error = float(np.max(relative_error))
    max_direction_error = float(np.max(np.abs(1.0 - direction_cosine)))
    passed = bool(max_relative_error < 1e-13 and max_direction_error < 1e-13)
    return BenchmarkResult(name='rebound_point_mass_force', passed=passed, summary_cn='Compare REBOUND basic gravity with the analytic GM/r^2 point-mass vector field across six decades in radius.', metrics={'maximum_relative_force_error': max_relative_error, 'maximum_direction_error': max_direction_error}, thresholds={'maximum_relative_force_error': 1e-13, 'maximum_direction_error': 1e-13}, series={'radius_kpc': radii.tolist(), 'relative_force_error': relative_error.tolist(), 'direction_cosine': direction_cosine.tolist()})

def _plummer_analytic(radii: np.ndarray, mass: float, scale_radius: float, gravity_constant: float=G_ASTRO) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    denominator2 = radii ** 2 + scale_radius ** 2
    potential = -gravity_constant * mass / np.sqrt(denominator2)
    force_x = -gravity_constant * mass * radii / denominator2 ** 1.5
    density = 3.0 * mass / (4.0 * math.pi * scale_radius ** 3) * (1.0 + radii ** 2 / scale_radius ** 2) ** (-2.5)
    enclosed_mass = mass * radii ** 3 / denominator2 ** 1.5
    return (potential, force_x, density, enclosed_mass)

def _hernquist_analytic(radii: np.ndarray, mass: float, scale_radius: float, gravity_constant: float=G_ASTRO) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    radius_plus_scale = radii + scale_radius
    potential = -gravity_constant * mass / radius_plus_scale
    force_x = -gravity_constant * mass / radius_plus_scale ** 2
    density = mass * scale_radius / (2.0 * math.pi * radii * radius_plus_scale ** 3)
    enclosed_mass = mass * radii ** 2 / radius_plus_scale ** 2
    return (potential, force_x, density, enclosed_mass)

def _benchmark_agama_spherical_model(model_name: str) -> BenchmarkResult:
    mass = 100000000.0
    scale_radius = 1.0
    radii = np.logspace(-3.0, 2.0, 81)
    points = np.column_stack((radii, np.zeros_like(radii), np.zeros_like(radii)))
    agama_gravity = float(agama.G)
    gravity_relative_difference = abs(agama_gravity - G_ASTRO) / G_ASTRO
    if model_name == 'Plummer':
        potential_model = agama.Potential(type='Plummer', mass=mass, scaleRadius=scale_radius)
        analytic = _plummer_analytic(radii, mass, scale_radius, gravity_constant=agama_gravity)
    elif model_name == 'Hernquist':
        potential_model = agama.Potential(type='Dehnen', mass=mass, scaleRadius=scale_radius, gamma=1.0)
        analytic = _hernquist_analytic(radii, mass, scale_radius, gravity_constant=agama_gravity)
    else:
        raise ValueError(f'unsupported model: {model_name}')
    measured_potential = np.asarray(potential_model.potential(points), dtype=float)
    measured_force_x = np.asarray(potential_model.force(points), dtype=float)[:, 0]
    measured_density = np.asarray(potential_model.density(points), dtype=float)
    measured_mass = np.asarray(potential_model.enclosedMass(radii), dtype=float)
    analytic_potential, analytic_force_x, analytic_density, analytic_mass = analytic

    def relative_error(measured: np.ndarray, expected: np.ndarray) -> np.ndarray:
        return np.abs(measured - expected) / np.maximum(np.abs(expected), TINY)
    potential_error = relative_error(measured_potential, analytic_potential)
    force_error = relative_error(measured_force_x, analytic_force_x)
    density_error = relative_error(measured_density, analytic_density)
    mass_error = relative_error(measured_mass, analytic_mass)
    maximum_error = float(max(np.max(potential_error), np.max(force_error), np.max(density_error), np.max(mass_error)))
    passed = bool(maximum_error < 5e-12 and gravity_relative_difference < 1e-08)
    return BenchmarkResult(name=f'agama_{model_name.lower()}_closed_form', passed=passed, summary_cn=f'AGAMA {model_name} continuous-model potential, force, density and enclosed mass are compared with independent closed-form formulas.', metrics={'maximum_all_quantity_relative_error': maximum_error, 'maximum_potential_error': float(np.max(potential_error)), 'maximum_force_error': float(np.max(force_error)), 'maximum_density_error': float(np.max(density_error)), 'maximum_enclosed_mass_error': float(np.max(mass_error)), 'agama_vs_project_G_relative_difference': gravity_relative_difference}, thresholds={'maximum_all_quantity_relative_error': 5e-12, 'maximum_agama_vs_project_G_relative_difference': 1e-08}, series={'radius_kpc': radii.tolist(), 'potential_relative_error': potential_error.tolist(), 'force_relative_error': force_error.tolist(), 'density_relative_error': density_error.tolist(), 'enclosed_mass_relative_error': mass_error.tolist()})

def _solve_periodic_poisson_fft(density_contrast: np.ndarray, box_length: float) -> tuple[np.ndarray, np.ndarray]:
    n_grid = int(density_contrast.shape[0])
    if density_contrast.shape != (n_grid, n_grid, n_grid):
        raise ValueError('density grid must be cubic')
    density_k = np.fft.fftn(density_contrast)
    wave = 2.0 * math.pi * np.fft.fftfreq(n_grid, d=box_length / n_grid)
    kx, ky, kz = np.meshgrid(wave, wave, wave, indexing='ij')
    k_squared = kx ** 2 + ky ** 2 + kz ** 2
    potential_k = np.zeros_like(density_k, dtype=np.complex128)
    nonzero = k_squared > 0.0
    potential_k[nonzero] = -4.0 * math.pi * G_ASTRO * density_k[nonzero] / k_squared[nonzero]
    potential = np.fft.ifftn(potential_k).real
    force_x = np.fft.ifftn(-1j * kx * potential_k).real
    force_y = np.fft.ifftn(-1j * ky * potential_k).real
    force_z = np.fft.ifftn(-1j * kz * potential_k).real
    force = np.stack((force_x, force_y, force_z), axis=-1)
    return (potential, force)

def _manufactured_fourier_fields(n_grid: int, modes: list[tuple[float, tuple[int, int, int], float]]) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    box_length = 2.0 * math.pi
    coordinates = np.arange(int(n_grid), dtype=float) * box_length / int(n_grid)
    x, y, z = np.meshgrid(coordinates, coordinates, coordinates, indexing='ij')
    density = np.zeros((n_grid, n_grid, n_grid), dtype=float)
    potential = np.zeros_like(density)
    force = np.zeros(density.shape + (3,), dtype=float)
    for amplitude, wave_vector, phase in modes:
        kx, ky, kz = wave_vector
        theta = kx * x + ky * y + kz * z + phase
        k_squared = float(kx * kx + ky * ky + kz * kz)
        density += amplitude * np.cos(theta)
        coefficient = 4.0 * math.pi * G_ASTRO * amplitude / k_squared
        potential += -coefficient * np.cos(theta)
        force[..., 0] += -coefficient * kx * np.sin(theta)
        force[..., 1] += -coefficient * ky * np.sin(theta)
        force[..., 2] += -coefficient * kz * np.sin(theta)
    return (density, potential, force, box_length)

def benchmark_fft_poisson(name: str, modes: list[tuple[float, tuple[int, int, int], float]]) -> BenchmarkResult:
    grid_sizes = np.asarray([16, 24, 32], dtype=int)
    potential_errors: list[float] = []
    force_errors: list[float] = []
    density_means: list[float] = []
    for n_grid in grid_sizes:
        density, expected_potential, expected_force, box_length = _manufactured_fourier_fields(int(n_grid), modes)
        measured_potential, measured_force = _solve_periodic_poisson_fft(density, box_length)
        potential_errors.append(float(np.max(np.abs(measured_potential - expected_potential))))
        force_errors.append(float(np.max(np.abs(measured_force - expected_force))))
        density_means.append(float(abs(np.mean(density))))
    potential_error_array = np.asarray(potential_errors, dtype=float)
    force_error_array = np.asarray(force_errors, dtype=float)
    maximum_potential_error = float(np.max(potential_error_array))
    maximum_force_error = float(np.max(force_error_array))
    potential_scale = max((4.0 * math.pi * G_ASTRO * abs(mode[0]) / float(sum((component * component for component in mode[1]))) for mode in modes))
    absolute_tolerance = 1e-11 * max(potential_scale, G_ASTRO)
    maximum_wave = max((math.sqrt(sum((component * component for component in mode[1]))) for mode in modes))
    force_tolerance = absolute_tolerance * maximum_wave
    passed = bool(maximum_potential_error < absolute_tolerance and maximum_force_error < force_tolerance and (max(density_means) < 1e-12))
    return BenchmarkResult(name=name, passed=passed, summary_cn='A manufactured Fourier-density solution in a periodic box tests FFT normalization, zero mode, Poisson kernel and spectral gradient.', metrics={'maximum_potential_absolute_error': maximum_potential_error, 'maximum_force_absolute_error': maximum_force_error, 'maximum_density_mean': float(max(density_means))}, thresholds={'maximum_potential_absolute_error': absolute_tolerance, 'maximum_force_absolute_error': force_tolerance, 'maximum_density_mean': 1e-12}, series={'n_grid': grid_sizes.astype(float).tolist(), 'potential_absolute_error': potential_errors, 'force_absolute_error': force_errors, 'density_mean_absolute': density_means})

def run_all_benchmarks() -> list[BenchmarkResult]:
    agama.setUnits(length=1.0, mass=1.0, velocity=1.0)
    return [benchmark_harmonic_leapfrog(), benchmark_kepler_orbit(0.0, 'rebound_kepler_circular'), benchmark_kepler_orbit(0.4, 'rebound_kepler_eccentric'), benchmark_rebound_point_mass_force(), _benchmark_agama_spherical_model('Plummer'), _benchmark_agama_spherical_model('Hernquist'), benchmark_fft_poisson('fft_poisson_single_mode', [(2.5, (1, 2, 1), 0.37)]), benchmark_fft_poisson('fft_poisson_multiple_modes', [(2.5, (1, 2, 1), 0.37), (-0.8, (3, 1, 2), -0.41), (1.2, (2, -2, 1), 0.83)])]

def _write_series_csv(results: list[BenchmarkResult], output_path: Path) -> None:
    lines = ['benchmark,series,index,value']
    for result in results:
        for series_name, values in result.series.items():
            for index, value in enumerate(values):
                lines.append(f'{result.name},{series_name},{index},{float(value):.17g}')
    output_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')

def _write_markdown_report(results: list[BenchmarkResult], provenance: dict[str, str], output_path: Path) -> None:
    passed_count = sum((result.passed for result in results))
    lines = ['# Analytic benchmark verification report', '', f'- Overall result: **{passed_count}/{len(results)} passed**', f"- Overall gate: **{('PASS' if passed_count == len(results) else 'FAIL')}**", f"- Generated at UTC: `{provenance['generated_at_utc']}`", f"- Python：`{provenance['python']}`", f"- Platform: `{provenance['platform']}`", f"- NumPy：`{provenance['numpy']}`", f"- REBOUND：`{provenance['rebound']}`", f"- AGAMA：`{provenance['agama']}`", '', '## Individual results', '']
    for result in results:
        lines.append(f"### {('PASS' if result.passed else 'FAIL')} `{result.name}`")
        lines.append('')
        lines.append(result.summary_cn)
        lines.append('')
        lines.append('Key metrics:')
        for key, value in result.metrics.items():
            lines.append(f'- `{key}` = `{value:.12e}`')
        lines.append('')
        lines.append('Preregistered thresholds:')
        for key, value in result.thresholds.items():
            lines.append(f'- `{key}` = `{value:.12e}`')
        lines.append('')
    lines.extend(['## Scope', '', 'This report validates only the listed minimal analytic problems. Multicomponent galaxies, Tree, PM, million-particle and long-term evolution require separate validation.', ''])
    output_path.write_text('\n'.join(lines), encoding='utf-8')

def _write_overview_plot(results: list[BenchmarkResult], output_path: Path) -> None:
    figure, axes = plt.subplots(2, 2, figsize=(13, 9))
    harmonic = next((result for result in results if result.name == 'harmonic_leapfrog_order'))
    axes[0, 0].loglog(harmonic.series['dt'], harmonic.series['state_error'], 'o-', label='harmonic state')
    circular = next((result for result in results if result.name == 'rebound_kepler_circular'))
    axes[0, 0].loglog(circular.series['dt_internal'], circular.series['state_error'], 's-', label='circular Kepler')
    eccentric = next((result for result in results if result.name == 'rebound_kepler_eccentric'))
    axes[0, 0].loglog(eccentric.series['dt_internal'], eccentric.series['state_error'], '^-', label='eccentric Kepler')
    axes[0, 0].set(title='Integrator convergence', xlabel='dt [internal]', ylabel='state error')
    axes[0, 0].legend()
    axes[0, 0].grid(True, which='both', alpha=0.25)
    point_mass = next((result for result in results if result.name == 'rebound_point_mass_force'))
    axes[0, 1].loglog(point_mass.series['radius_kpc'], np.maximum(point_mass.series['relative_force_error'], 1e-18), 'o-')
    axes[0, 1].set(title='REBOUND point-mass force', xlabel='radius [kpc]', ylabel='relative error')
    axes[0, 1].set_ylim(1e-18, 1e-14)
    axes[0, 1].grid(True, which='both', alpha=0.25)
    for model_key, marker in [('agama_plummer_closed_form', 'o'), ('agama_hernquist_closed_form', 's')]:
        result = next((item for item in results if item.name == model_key))
        axes[1, 0].loglog(result.series['radius_kpc'], np.maximum(result.series['potential_relative_error'], 1e-18), marker + '-', markevery=8, label=model_key.replace('agama_', ''))
    axes[1, 0].set(title='AGAMA closed-form potential', xlabel='radius [kpc]', ylabel='relative error')
    axes[1, 0].set_ylim(1e-18, 1e-14)
    axes[1, 0].legend()
    axes[1, 0].grid(True, which='both', alpha=0.25)
    for fft_name, marker in [('fft_poisson_single_mode', 'o'), ('fft_poisson_multiple_modes', 's')]:
        result = next((item for item in results if item.name == fft_name))
        axes[1, 1].semilogy(result.series['n_grid'], np.maximum(result.series['force_absolute_error'], TINY), marker + '-', label=fft_name.replace('fft_poisson_', ''))
    axes[1, 1].set(title='FFT manufactured Poisson force', xlabel='grid cells per axis', ylabel='maximum absolute error')
    axes[1, 1].legend()
    axes[1, 1].grid(True, which='both', alpha=0.25)
    figure.tight_layout()
    figure.savefig(output_path, dpi=180)
    plt.close(figure)

def run_and_write(output_directory: Path) -> tuple[list[BenchmarkResult], dict[str, str]]:
    output_directory.mkdir(parents=True, exist_ok=True)
    results = run_all_benchmarks()
    provenance = {'generated_at_utc': datetime.now(timezone.utc).isoformat(), 'python': sys.version.replace('\n', ' '), 'platform': platform.platform(), 'numpy': np.__version__, 'rebound': rebound.__version__, 'agama': str(getattr(agama, '__version__', 'unknown'))}
    payload = {'schema': 'galaxy-lab/analytic-v1', 'provenance': provenance, 'all_passed': all((result.passed for result in results)), 'results': [asdict(result) for result in results]}
    (output_directory / 'analytic_benchmarks.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    _write_series_csv(results, output_directory / 'analytic_series.csv')
    _write_markdown_report(results, provenance, output_directory / 'analytic_verification_report.md')
    _write_overview_plot(results, output_directory / 'analytic_overview.png')
    return (results, provenance)

def main() -> int:
    parser = argparse.ArgumentParser(description='Run the Galaxy Phase-Space Laboratory analytic validation matrix.')
    parser.add_argument('--output', type=Path, required=True, help='Directory for JSON, CSV, Markdown and PNG output.')
    arguments = parser.parse_args()
    results, _provenance = run_and_write(arguments.output.resolve())
    for result in results:
        print(f"{('PASS' if result.passed else 'FAIL')} {result.name}")
    print(f'REPORT {arguments.output.resolve()}')
    return 0 if all((result.passed for result in results)) else 2
if __name__ == '__main__':
    raise SystemExit(main())
