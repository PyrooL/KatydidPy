import json
import yaml
from pathlib import Path

N_FFT = 8192
F_MAX = 2400e6
LO1 = 17.9e9
LO2 = 19.9e9
ROACH_AVG = 2
HEADER_BYTES = 32
TRAP_SIGNAL_BIN = 301
TRAP_SIGNAL_POWER = 25

_base_config = {
    "DAQ": {
        "nFFT": N_FFT,
        "freq_min": 0.0e6,
        "freq_max": F_MAX,
        "LO": LO1,
        "ROACH_avg": ROACH_AVG,
    },
    "spec": {
        "packets": 1000,
        "header_bytes": HEADER_BYTES,
    },
    "speck": {
        "slices": int(F_MAX / (N_FFT * ROACH_AVG)) # 146484
        "header_bytes": HEADER_BYTES,
        "trap_signal_bin": TRAP_SIGNAL_BIN,
        "trap_signal_power": TRAP_SIGNAL_POWER,
    },
    "discrim": {
        "min_bin": TRAP_SIGNAL_BIN - 1,
        "max_bin": N_FFT - 1,
        "snr_threshold": 7,
        "modulate": False,
    },
    "ltf": {
        "min_frequency": 100e6,
        "max_frequency": 2400e6,
        "frequency_acceptance": 8e5,
        "time_gap_tolerance": float = 1e-4,
        "initial_frequency_acceptance": 0.,
        "initial_time_acceptance": 0.,
        "initial_slope": 3.0e8,
        "rel_slope_diff_to_expand": 0.2,
        "n_slope_slices": int = 5,
        "min_points": int = 8,
        "max_points": int = int(1e8),
        "min_slope": float = 0.,
    }
}

class Config:
    def __init__(self, config_dict = None):
        self.config = sanitize(_base_config)
        if config_dict is not None:
            self.update(config_dict)
    def update(self, config_dict):
        config_dict = sanitize(config_dict)
        for module_name, module_dict in config_dict.items():
            for param_name, value in module_dict.items():
                self.config[module_name][param_name] = value
        return self.config
    def reset(self):
        self.config = sanitize(_base_config)
    def load(self, filepath):
        p = Path(filepath)
        loaded = {}
        if p.suffix == ".json":
            loaded = _load_json(p)
        elif p.suffix == ".yaml":
            loaded = _load_yaml(p)
        self.update(loaded)
    def dump(self, filepath):
        self.config = sanitize(self.config)
        p = Path(filepath)
        if p.suffix == ".json":
            _save_json(self.config, p)
        elif p.suffix == ".yaml":
            _save_yaml(self.config, p)

def sanitize(x):
    """
    Convert numpy types to pure Python types, otherwise yaml and json dump 
    will print binary for numpy types
    """
    if isinstance(x, dict):
        return {k: sanitize(v) for k, v in x.items()}

    if isinstance(x, (list, tuple)):
        return [sanitize(v) for v in x]

    if isinstance(x, np.ndarray):
        return sanitize(x.tolist())

    if isinstance(x, np.generic):
        return x.item()

    return x

def _load_json(json_path):
    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)

def _load_yaml(yaml_path):
    with open(yaml_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def _save_json(data, json_path):
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

def _save_yaml(data, json_path):
    with open(yaml_file, "w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False)

