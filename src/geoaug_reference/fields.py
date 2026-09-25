from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter, zoom


def standardized(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=np.float32)
    mean = float(values.mean())
    std = float(values.std())
    return ((values - mean) / max(std, 1.0e-6)).astype(np.float32)


def correlated_field_2d(shape, ranges_m, dx_m, dy_m, rng):
    noise = rng.normal(size=shape).astype(np.float32)
    sigma = (max(ranges_m[0] / dx_m, 0.6), max(ranges_m[1] / dy_m, 0.6))
    field = gaussian_filter(noise, sigma=sigma, mode="reflect")
    return standardized(field)


def correlated_field_3d_to_npy(path: str | Path, shape, ranges_m, spacing_m, rng, *, coarsen_xy: int = 1, n_modes: int = 7):
    """Generate a correlated 3-D latent field using a fast low-rank expansion.

    Each mode is the outer product of an anisotropically correlated 2-D lateral
    field and a correlated 1-D stratigraphic series. The sum of several modes
    produces non-separable 3-D heterogeneity while keeping correlation scales
    expressed in metres and avoiding the very high cost of full 3-D Gaussian
    convolution on regional full-resolution grids.
    """
    path = Path(path)
    nx, ny, ns = map(int, shape)
    dx, dy, ds = map(float, spacing_m)
    rx, ry, rs = map(float, ranges_m)
    field = np.zeros((nx, ny, ns), dtype=np.float32)
    for _ in range(max(3, int(n_modes))):
        lateral = rng.normal(size=(nx, ny)).astype(np.float32)
        lateral = gaussian_filter(lateral, sigma=(max(rx/dx,0.6), max(ry/dy,0.6)), mode="reflect")
        lateral = standardized(lateral)
        vertical = rng.normal(size=ns).astype(np.float32)
        vertical = gaussian_filter(vertical, sigma=max(rs/ds,0.6), mode="reflect")
        vertical = standardized(vertical)
        field += lateral[..., None] * vertical[None, None, :]
    # Add a weaker stationary lateral component and a weaker vertical component.
    lateral_bg = standardized(gaussian_filter(rng.normal(size=(nx, ny)).astype(np.float32), sigma=(max(1.6*rx/dx,0.6), max(1.6*ry/dy,0.6)), mode="reflect"))
    vertical_bg = standardized(gaussian_filter(rng.normal(size=ns).astype(np.float32), sigma=max(1.6*rs/ds,0.6), mode="reflect"))
    field += 0.35 * lateral_bg[..., None] + 0.25 * vertical_bg[None, None, :]
    field = standardized(field)
    np.save(path, field.astype(np.float32), allow_pickle=False)
    return path


def sample_strat_field(field: np.ndarray, tau: np.ndarray) -> np.ndarray:
    """Linearly sample a field [x,y,s] using local tau in [0,1]."""
    ns = field.shape[2]
    pos = np.clip(tau, 0.0, 1.0) * (ns - 1)
    lo = np.floor(pos).astype(np.int32)
    hi = np.minimum(lo + 1, ns - 1)
    w = (pos - lo).astype(np.float32)
    a = np.take_along_axis(field, lo, axis=2)
    b = np.take_along_axis(field, hi, axis=2)
    return (a + w * (b - a)).astype(np.float32)


def softmax(scores: np.ndarray, axis: int = -1) -> np.ndarray:
    shifted = scores - np.max(scores, axis=axis, keepdims=True)
    expv = np.exp(shifted)
    return expv / np.sum(expv, axis=axis, keepdims=True)


def logistic(x):
    x = np.clip(x, -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-x))
