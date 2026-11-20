#!/usr/bin/env python3
"""Extract complete vertical virtual wells from GeoAug Benchmark v8 NPY models.

The full-resolution v8 benchmark stores every depth-domain variable on the same
[x, y, z] grid. This utility selects the nearest lateral grid node and exports
one internally consistent vertical column. By default it exports the complete
well: geology, mineralogy, pore system/DEM inputs, fluids, diagenetic/frame
state, RPM inputs, independent ground truth and depth-aligned PS01-PS05 + FULL.

Examples
--------
Single complete well::

    python scripts/extract_virtual_wells_npy.py \
      outputs/full_resolution_models/buzios/Buzios_3x3km_v8 \
      --x-m 1200 --y-m 1800 --well-name BUZ_W01 \
      --output wells/BUZ_W01.csv

Batch extraction from a CSV with columns name,x_m,y_m::

    python scripts/extract_virtual_wells_npy.py MODEL_ROOT \
      --locations-csv examples/virtual_well_locations.csv \
      --output-dir wells/
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import re
from pathlib import Path
from typing import Iterable

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
GROUP_ORDER = (
    "geology",
    "mineralogy",
    "pore_system",
    "fluids",
    "diagenesis",
    "rpm_inputs",
    "truth",
    "seismic/depth_aligned",
)

RPM_GROUPS = {"geology", "mineralogy", "pore_system", "fluids", "diagenesis", "rpm_inputs"}


def _load(root: Path, logical_path: str, mmap_mode: str | None = "r") -> np.ndarray:
    return np.load(root / f"{logical_path}.npy", mmap_mode=mmap_mode, allow_pickle=False)


def _safe_name(text: str) -> str:
    text = re.sub(r"[^A-Za-z0-9_.-]+", "_", text.strip())
    return text.strip("_") or "virtual_well"


def _column_name(logical_path: str) -> str:
    if logical_path == "coordinates/z_tvdss_m":
        return "DEPTH_TVDSS_M"
    if logical_path == "mapping/twt_s":
        return "TWT_S"
    parts = logical_path.split("/")
    base = parts[-1].upper()
    if logical_path.startswith("truth/"):
        return f"TRUE_{base}"
    if logical_path.startswith("seismic/depth_aligned/"):
        return f"SEIS_{base}"
    return base


def _catalog() -> dict:
    path = ROOT / "schemas" / "variable_catalog.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _catalog_entry(catalog: dict, scenario: str, logical_path: str) -> dict:
    common = catalog.get("common", {})
    specific = catalog.get(scenario, {})
    if logical_path in specific:
        return dict(specific[logical_path])
    if logical_path in common:
        return dict(common[logical_path])
    # Catalog uses compact wildcard entries for seismic.
    if logical_path.startswith("seismic/depth_aligned/"):
        key = "seismic/depth_aligned/FULL" if logical_path.endswith("/FULL") else "seismic/depth_aligned/PS01-PS05"
        return dict(common.get(key, {"role": "derived observation", "units": "relative amplitude"}))
    if logical_path == "mapping/twt_s":
        return dict(common.get("mapping/twt_s", {"role": "coordinate", "units": "s"}))
    return {}


def _scenario(root: Path) -> str:
    meta_path = root / "metadata" / "model.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        value = str(meta.get("scenario", "")).lower()
        if value in {"buzios", "seal"}:
            return value
    name = root.name.lower()
    if "buz" in name:
        return "buzios"
    if "seal" in name or "sergipe" in name:
        return "seal"
    return "unknown"


def _discover_3d_paths(root: Path, groups: Iterable[str]) -> list[str]:
    paths: list[str] = []
    for group in groups:
        directory = root / group
        if not directory.exists():
            continue
        for path in sorted(directory.glob("*.npy")):
            logical = str(path.relative_to(root).with_suffix("")).replace("\\", "/")
            arr = np.load(path, mmap_mode="r", allow_pickle=False)
            if arr.ndim == 3 and logical != "geology/reservoir_mask":
                paths.append(logical)
    return paths


def _ordered_paths(root: Path, scenario: str, mode: str, custom: list[str] | None) -> list[str]:
    if mode == "custom":
        if not custom:
            raise ValueError("--datasets is required when --mode custom is used")
        paths = [p[:-4] if p.endswith(".npy") else p for p in custom]
    elif mode == "rpm":
        paths = _discover_3d_paths(root, [g for g in GROUP_ORDER if g in RPM_GROUPS])
        catalog = _catalog()
        paths = [p for p in paths if _catalog_entry(catalog, scenario, p).get("role", "input") == "input"]
    elif mode == "truth":
        paths = _discover_3d_paths(root, ["truth"])
    elif mode == "seismic":
        paths = _discover_3d_paths(root, ["seismic/depth_aligned"])
    else:  # complete
        paths = _discover_3d_paths(root, GROUP_ORDER)

    # mapping/twt_s is a depth-domain coordinate and is useful in every mode.
    if (root / "mapping" / "twt_s.npy").exists() and "mapping/twt_s" not in paths:
        paths.insert(0, "mapping/twt_s")

    # Stable human-oriented order: TWT, geology, mineralogy, pores, fluids,
    # frame state, RPM inputs, truth, then seismic.
    def key(path: str) -> tuple[int, str]:
        if path == "mapping/twt_s":
            return (-1, path)
        for index, group in enumerate(GROUP_ORDER):
            if path.startswith(group + "/"):
                return (index, path)
        return (999, path)

    return sorted(dict.fromkeys(paths), key=key)


def _nearest_index(axis: np.ndarray, requested: float, label: str) -> int:
    amin, amax = float(axis[0]), float(axis[-1])
    if requested < amin or requested > amax:
        raise ValueError(f"requested {label}={requested:g} m lies outside model range [{amin:g}, {amax:g}] m")
    return int(np.argmin(np.abs(np.asarray(axis, dtype=float) - requested)))


def _write_csv(path: Path, columns: list[str], arrays: list[np.ndarray]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(columns)
        for row in zip(*arrays):
            writer.writerow([value.item() if isinstance(value, np.generic) else value for value in row])


def _write_native_time_seismic(root: Path, ix: int, iy: int, output_csv: Path) -> Path | None:
    directory = root / "seismic" / "time"
    time_path = directory / "twt_s.npy"
    if not time_path.exists():
        return None
    paths = []
    for name in ("PS01", "PS02", "PS03", "PS04", "PS05", "FULL"):
        p = directory / f"{name}.npy"
        if p.exists():
            paths.append((name, p))
    if not paths:
        return None
    twt = np.load(time_path, mmap_mode="r", allow_pickle=False)
    columns = ["TWT_S"] + [f"SEIS_{name}" for name, _ in paths]
    arrays = [np.asarray(twt)] + [np.asarray(np.load(p, mmap_mode="r", allow_pickle=False)[ix, iy, :]) for _, p in paths]
    _write_csv(output_csv, columns, arrays)
    return output_csv


def extract_one(
    root: Path,
    x_request: float,
    y_request: float,
    output_csv: Path,
    *,
    well_name: str,
    mode: str = "complete",
    custom: list[str] | None = None,
    reservoir_only: bool = True,
    include_native_time_seismic: bool = False,
) -> dict:
    root = root.resolve()
    try:
        source_model = str(root.relative_to(ROOT))
    except ValueError:
        source_model = str(root)
    x = _load(root, "coordinates/x_m", None)
    y = _load(root, "coordinates/y_m", None)
    z = _load(root, "coordinates/z_tvdss_m", None)
    ix = _nearest_index(x, x_request, "x")
    iy = _nearest_index(y, y_request, "y")
    scenario = _scenario(root)

    mask = _load(root, "geology/reservoir_mask")[ix, iy, :].astype(bool)
    selection = mask if reservoir_only else np.ones_like(mask, dtype=bool)
    if not np.any(selection):
        raise RuntimeError("selected column contains no valid reservoir samples")

    logical_paths = _ordered_paths(root, scenario, mode, custom)
    catalog = _catalog()
    columns = ["DEPTH_TVDSS_M"]
    arrays: list[np.ndarray] = [np.asarray(z[selection])]
    variable_meta = [{
        "column": "DEPTH_TVDSS_M",
        "logical_path": "coordinates/z_tvdss_m",
        "role": "coordinate",
        "units": "m TVDSS",
    }]
    used_columns = {"DEPTH_TVDSS_M"}

    for logical in logical_paths:
        path = root / f"{logical}.npy"
        if not path.exists():
            if mode == "custom":
                raise FileNotFoundError(path)
            continue
        arr = np.load(path, mmap_mode="r", allow_pickle=False)
        if arr.ndim != 3 or arr.shape[:2] != (len(x), len(y)) or arr.shape[2] != len(z):
            if mode == "custom":
                raise ValueError(f"{logical} is not compatible with the [x,y,z] property grid")
            continue
        col = _column_name(logical)
        if col in used_columns:
            col = logical.replace("/", "__").upper()
        used_columns.add(col)
        columns.append(col)
        arrays.append(np.asarray(arr[ix, iy, :][selection]))
        entry = _catalog_entry(catalog, scenario, logical)
        variable_meta.append({
            "column": col,
            "logical_path": logical,
            "role": entry.get("role", "unspecified"),
            "units": entry.get("units", "unspecified"),
        })

    _write_csv(output_csv, columns, arrays)

    top = float(_load(root, "geology/top_depth_m", None)[ix, iy]) if (root / "geology/top_depth_m.npy").exists() else None
    base = float(_load(root, "geology/base_depth_m", None)[ix, iy]) if (root / "geology/base_depth_m.npy").exists() else None
    actual_x, actual_y = float(x[ix]), float(y[iy])
    dz = float(np.median(np.diff(np.asarray(z, dtype=float)))) if len(z) > 1 else None
    metadata = {
        "benchmark_version": "8",
        "source_model": source_model,
        "scenario": scenario,
        "well_name": well_name,
        "requested_xy_m": [float(x_request), float(y_request)],
        "extracted_xy_m": [actual_x, actual_y],
        "grid_indices": [ix, iy],
        "lateral_offset_from_request_m": float(math.hypot(actual_x - x_request, actual_y - y_request)),
        "top_depth_tvdss_m": top,
        "base_depth_tvdss_m": base,
        "depth_sampling_m": dz,
        "reservoir_only": bool(reservoir_only),
        "n_rows": int(selection.sum()),
        "mode": mode,
        "csv_file": output_csv.name,
        "variables": variable_meta,
    }

    if include_native_time_seismic:
        time_csv = output_csv.with_name(output_csv.stem + "_native_seismic_time.csv")
        written = _write_native_time_seismic(root, ix, iy, time_csv)
        if written:
            metadata["native_time_seismic_csv"] = written.name

    meta_path = output_csv.with_name(output_csv.stem + "_metadata.json")
    meta_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return metadata


def _read_locations(path: Path) -> list[tuple[str, float, float]]:
    rows = []
    with path.open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        required = {"name", "x_m", "y_m"}
        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError("locations CSV must contain columns: name,x_m,y_m")
        for row in reader:
            rows.append((_safe_name(row["name"]), float(row["x_m"]), float(row["y_m"])))
    if not rows:
        raise ValueError("locations CSV contains no wells")
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("model_root", type=Path, help="v8 NPY model root, e.g. Buzios_3x3km_v8")
    parser.add_argument("--x-m", type=float, help="requested X coordinate for a single well")
    parser.add_argument("--y-m", type=float, help="requested Y coordinate for a single well")
    parser.add_argument("--well-name", default="virtual_well", help="well name stored in metadata")
    parser.add_argument("--output", type=Path, help="output CSV for a single well")
    parser.add_argument("--locations-csv", type=Path, help="batch CSV with name,x_m,y_m")
    parser.add_argument("--output-dir", type=Path, help="batch output directory")
    parser.add_argument("--mode", choices=("complete", "rpm", "truth", "seismic", "custom"), default="complete")
    parser.add_argument("--datasets", nargs="*", help="logical paths used with --mode custom")
    parser.add_argument("--full-depth", action="store_true", help="include samples outside the reservoir mask")
    parser.add_argument("--include-native-time-seismic", action="store_true", help="also write a second CSV with native TWT seismic traces")
    args = parser.parse_args()

    if args.locations_csv:
        if args.x_m is not None or args.y_m is not None or args.output is not None:
            parser.error("--locations-csv batch mode cannot be combined with --x-m/--y-m/--output")
        if args.output_dir is None:
            parser.error("--output-dir is required with --locations-csv")
        locations = _read_locations(args.locations_csv)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        summaries = []
        for name, x_m, y_m in locations:
            output = args.output_dir / f"{name}.csv"
            summaries.append(extract_one(
                args.model_root, x_m, y_m, output,
                well_name=name, mode=args.mode, custom=args.datasets,
                reservoir_only=not args.full_depth,
                include_native_time_seismic=args.include_native_time_seismic,
            ))
        print(json.dumps({"status": "OK", "wells": summaries}, indent=2, ensure_ascii=False))
        return 0

    if args.x_m is None or args.y_m is None or args.output is None:
        parser.error("single-well mode requires --x-m, --y-m and --output")
    summary = extract_one(
        args.model_root, args.x_m, args.y_m, args.output,
        well_name=_safe_name(args.well_name), mode=args.mode, custom=args.datasets,
        reservoir_only=not args.full_depth,
        include_native_time_seismic=args.include_native_time_seismic,
    )
    print(json.dumps({"status": "OK", **summary}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
