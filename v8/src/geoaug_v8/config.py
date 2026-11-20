from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ScenarioConfig:
    raw: dict

    @property
    def scenario(self) -> str:
        return self.raw["scenario"]

    @property
    def display_name(self) -> str:
        return self.raw["display_name"]

    @property
    def seed(self) -> int:
        return int(self.raw["seed"])

    @property
    def grid(self) -> dict:
        return self.raw["grid"]

    @property
    def seismic(self) -> dict:
        return self.raw["seismic"]

    @property
    def overburden(self) -> dict:
        return self.raw["overburden"]


def load_config(path: str | Path, profile: str = "full") -> ScenarioConfig:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if profile == "full":
        return ScenarioConfig(raw)
    if profile not in {"quick", "quick_validation", "smoke"}:
        raise ValueError("profile must be 'full' or 'quick' ('smoke' is retained as a backward-compatible alias)")
    quick = copy.deepcopy(raw)
    quick["grid"]["nx"] = 31
    quick["grid"]["ny"] = 31
    quick["grid"]["extent_x_m"] = 600.0
    quick["grid"]["extent_y_m"] = 600.0
    quick["grid"]["latent_ds_m"] = 2.4
    quick["seed"] = int(raw["seed"]) + 700000
    return ScenarioConfig(quick)


def dump_resolved_config(config: ScenarioConfig, path: str | Path) -> None:
    Path(path).write_text(json.dumps(config.raw, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
