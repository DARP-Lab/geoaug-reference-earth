from __future__ import annotations

import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def save(root: Path, logical: str, data) -> None:
    path = root / f"{logical}.npy"
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, np.asarray(data), allow_pickle=False)


class VirtualWellExtractorTests(unittest.TestCase):
    def test_complete_virtual_well_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            tmp_path = Path(directory)
            model = tmp_path / "Buzios_3x3km_v8_quick_validation"
            x = np.array([0.0, 20.0])
            y = np.array([0.0, 20.0])
            z = np.array([1000.0, 1000.3, 1000.6, 1000.9])
            shape = (2, 2, 4)
            mask = np.ones(shape, dtype=np.uint8)
            save(model, "coordinates/x_m", x)
            save(model, "coordinates/y_m", y)
            save(model, "coordinates/z_tvdss_m", z)
            save(model, "geology/reservoir_mask", mask)
            save(model, "geology/top_depth_m", np.full((2, 2), 1000.0))
            save(model, "geology/base_depth_m", np.full((2, 2), 1000.9))
            save(model, "geology/facies", np.ones(shape, dtype=np.int16))
            save(model, "geology/zone", np.full(shape, 100, dtype=np.int16))
            save(model, "geology/depositional_element", np.zeros(shape, dtype=np.int16))
            save(model, "pore_system/phi", np.full(shape, 0.15, dtype=np.float32))
            save(model, "pore_system/aspect_ratio_compliant", np.full(shape, 0.02, dtype=np.float32))
            save(model, "rpm_inputs/Kmatrix", np.full(shape, 60e9, dtype=np.float32))
            save(model, "truth/Vp", np.full(shape, 4500.0, dtype=np.float32))
            save(model, "mapping/twt_s", np.broadcast_to(np.array([4.0, 4.00013, 4.00026, 4.00039], dtype=np.float32), shape))
            for name in ("PS01", "PS02", "PS03", "PS04", "PS05", "FULL"):
                save(model, f"seismic/depth_aligned/{name}", np.full(shape, 0.01, dtype=np.float32))
            (model / "metadata").mkdir(parents=True, exist_ok=True)
            (model / "metadata/model.json").write_text(json.dumps({"scenario": "buzios", "benchmark_version": "8.0"}), encoding="utf-8")

            output = tmp_path / "W01.csv"
            subprocess.run([
                sys.executable,
                str(ROOT / "scripts" / "extract_virtual_wells_npy.py"),
                str(model),
                "--x-m", "19", "--y-m", "1", "--well-name", "W01", "--output", str(output),
            ], check=True, capture_output=True, text=True)

            with output.open("r", newline="", encoding="utf-8") as stream:
                header = next(csv.reader(stream))
            for required in ("DEPTH_TVDSS_M", "TWT_S", "PHI", "ASPECT_RATIO_COMPLIANT", "KMATRIX", "TRUE_VP", "SEIS_PS01", "SEIS_FULL"):
                self.assertIn(required, header)
            metadata = json.loads((tmp_path / "W01_metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(metadata["extracted_xy_m"], [20.0, 0.0])
            self.assertEqual(metadata["n_rows"], 4)
            self.assertEqual(metadata["mode"], "complete")


if __name__ == "__main__":
    unittest.main()
