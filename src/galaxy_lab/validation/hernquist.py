import numpy as np

def density(r, mass, scale):
    r = np.asarray(r, dtype=float)
    return mass * scale / (2 * np.pi * r * (r + scale) ** 3)

def enclosed_mass(r, mass, scale):
    r = np.asarray(r, dtype=float)
    return mass * r ** 2 / (r + scale) ** 2

def radial_profile(position, masses, bins):
    r = np.linalg.norm(position, axis=1)
    shell_mass, edges = np.histogram(r, bins=bins, weights=masses)
    volume = 4 * np.pi / 3 * (edges[1:] ** 3 - edges[:-1] ** 3)
    return (0.5 * (edges[1:] + edges[:-1]), shell_mass / volume)
