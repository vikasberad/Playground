import os
from dataclasses import dataclass
from typing import Any, Dict

import yaml


def load_yaml(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


@dataclass
class DTAConfig:
    models: Dict[str, Any]
    coach: Dict[str, Any]
    telemetry: Dict[str, Any]


def load_configs(repo_root: str) -> DTAConfig:
    models_cfg = load_yaml(os.path.join(repo_root, "configs", "models.yaml"))
    coach_cfg = load_yaml(os.path.join(repo_root, "configs", "coach.yaml"))
    telemetry_cfg = load_yaml(os.path.join(repo_root, "configs", "telemetry.yaml"))
    return DTAConfig(models=models_cfg, coach=coach_cfg, telemetry=telemetry_cfg)


def get_env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.lower() in {"1", "true", "yes", "on"}


def get_env(name: str, default: str = "") -> str:
    return os.getenv(name, default)

