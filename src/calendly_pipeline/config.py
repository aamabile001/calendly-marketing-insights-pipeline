from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import json


@dataclass(frozen=True)
class PipelineConfig:
    raw: dict[str, Any]
    base_uri: str

    def table_uri(self, table_key: str) -> str:
        storage = self.raw["storage"]
        return str(Path(self.base_uri) / storage[table_key]).replace("\\", "/")


def load_config(path: str | Path) -> PipelineConfig:
    config_path = Path(path)
    try:
        import yaml

        with config_path.open("r", encoding="utf-8") as file:
            raw = yaml.safe_load(file)
    except ModuleNotFoundError:
        json_path = config_path.with_suffix(".json")
        with json_path.open("r", encoding="utf-8") as file:
            raw = json.load(file)
    return PipelineConfig(raw=raw, base_uri=raw["storage"]["base_uri"])
