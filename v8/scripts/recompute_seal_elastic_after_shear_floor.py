#!/usr/bin/env python3
"""Apply the definitive SEAL Gdry floor to an existing NPY realization."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np


def load(root, path, mode="r"):
    return np.load(root / (path + ".npy"), mmap_mode=mode, allow_pickle=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model_root", type=Path)
    parser.add_argument("--z-chunk", type=int, default=24)
    args = parser.parse_args()
    root = args.model_root
    mask = load(root, "geology/reservoir_mask")
    gmatrix = load(root, "rpm_inputs/Gmatrix")
    ksat = load(root, "truth/Ksat")
    rho = load(root, "truth/rho_sat")
    gdry = load(root, "truth/Gdry", "r+")
    vp = load(root, "truth/Vp", "r+")
    vs = load(root, "truth/Vs", "r+")
    ip = load(root, "truth/Ip", "r+")
    is_ = load(root, "truth/Is", "r+")
    vpvs = load(root, "truth/VpVs", "r+")
    nz = mask.shape[2]
    for start in range(0, nz, args.z_chunk):
        stop = min(start + args.z_chunk, nz)
        sl = np.s_[:, :, start:stop]
        valid = mask[sl].astype(bool)
        g = np.maximum(np.asarray(gdry[sl]), np.float32(0.075) * np.asarray(gmatrix[sl])).astype(np.float32)
        r = np.asarray(rho[sl])
        p = np.sqrt((np.asarray(ksat[sl]) + np.float32(4.0/3.0) * g) / r).astype(np.float32)
        s = np.sqrt(g / r).astype(np.float32)
        for array in (g, p, s):
            array[~valid] = np.nan
        gdry[sl] = g; vp[sl] = p; vs[sl] = s
        ip_chunk = (p*r).astype(np.float32); is_chunk = (s*r).astype(np.float32)
        ratio = (p/np.maximum(s, 1.0)).astype(np.float32)
        ip_chunk[~valid] = np.nan; is_chunk[~valid] = np.nan; ratio[~valid] = np.nan
        ip[sl] = ip_chunk; is_[sl] = is_chunk; vpvs[sl] = ratio
    for array in (gdry, vp, vs, ip, is_, vpvs):
        array.flush()
    print(root)


if __name__ == "__main__":
    main()
