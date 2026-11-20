from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from geoaug_v8.config import load_config
from geoaug_v8.npy_backend import generate_physical_npy
from geoaug_v8.validation_npy import validate_npy


class QuickValidationTests(unittest.TestCase):
    def _run_scenario(self, config_name):
        with tempfile.TemporaryDirectory() as directory:
            cfg = load_config(ROOT / "configs" / config_name, "quick")
            model = generate_physical_npy(cfg, Path(directory), z_chunk=16)
            report = validate_npy(model, n_traces=40)
            self.assertEqual(report["status"], "PASS", report)
            metrics = report["metrics"]
            self.assertLess(metrics["corr_phi_vp_global"], -0.30)
            self.assertLess(metrics["corr_phi_vs_global"], -0.25)
            self.assertLess(metrics["corr_phi_rho_global"], -0.45)
            self.assertLess(metrics["nearest_centroid_facies_balanced_accuracy"], 0.92)
            self.assertGreater(metrics["phi_vp_largest_component_fraction"], 0.82)
            self.assertGreater(metrics["phi_vs_largest_component_fraction"], 0.82)
            self.assertGreater(metrics["phi_rho_largest_component_fraction"], 0.82)

    def test_buzios_quick_validation(self):
        self._run_scenario("buzios_3x3km.json")

    def test_seal_quick_validation(self):
        self._run_scenario("seal_5x5km.json")


if __name__ == "__main__":
    unittest.main()
