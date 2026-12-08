import numpy as np

def compare_accelerations(reference, candidate, floor=1e-30):
    reference, candidate = (np.asarray(reference), np.asarray(candidate))
    absolute = np.linalg.norm(candidate - reference, axis=1)
    relative = absolute / np.maximum(np.linalg.norm(reference, axis=1), floor)
    ref_norm = np.linalg.norm(reference, axis=1)
    cand_norm = np.linalg.norm(candidate, axis=1)
    cosine = np.sum(reference * candidate, axis=1) / np.maximum(ref_norm * cand_norm, floor)
    return {'n': len(relative), 'median_relative': float(np.median(relative)), 'p95_relative': float(np.quantile(relative, 0.95)), 'max_relative': float(np.max(relative)), 'median_direction_cosine': float(np.median(np.clip(cosine, -1, 1))), 'median_magnitude_ratio': float(np.median(cand_norm / np.maximum(ref_norm, floor)))}

def radial_force_bias(position, reference, candidate, bins=16):
    """Radial averaging separates representation bias from particle scatter."""
    radius = np.linalg.norm(position, axis=1)
    direction = position / np.maximum(radius[:, None], 1e-30)
    ref_radial = np.sum(reference * direction, axis=1)
    cand_radial = np.sum(candidate * direction, axis=1)
    positive = radius[radius > 0]
    edges = np.geomspace(positive.min(), positive.max(), bins + 1)
    index = np.digitize(radius, edges) - 1
    rows = []
    for i in range(bins):
        mask = index == i
        if mask.sum() < 8:
            continue
        ref = float(np.median(ref_radial[mask]))
        cand = float(np.median(cand_radial[mask]))
        rows.append({'r_inner': float(edges[i]), 'r_outer': float(edges[i + 1]), 'n': int(mask.sum()), 'reference_radial': ref, 'candidate_radial': cand, 'fractional_bias': (cand - ref) / max(abs(ref), 1e-30)})
    return rows
