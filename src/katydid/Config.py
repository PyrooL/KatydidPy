import json
import yaml
from pathlib import Path

import numpy as np

N_FFT = 8192
F_MAX = 2400e6
LO1 = 17.9e9
LO2 = 19.9e9
ROACH_AVG = 2
HEADER_BYTES = 32
TRAP_SIGNAL_BIN = 301
TRAP_SIGNAL_POWER = 25

_base_config : dict[str, dict] = {
    "DAQ": {
        "n_FFT": N_FFT,
        "bandwidth_hz": F_MAX,
        "LO_hz": LO1,
        "ROACH_avg": ROACH_AVG,
    },
    "spec": {
        "packets": 1000,
        "header_bytes": HEADER_BYTES,
    },
    "speck": {
        "slices": int(F_MAX / (N_FFT * ROACH_AVG)),
        "header_bytes": HEADER_BYTES,
        # "spec_freq_avg": 1, # number of freq bins to average (for improving SNR with nonzero df/dt)
    },
    "discrim": {
        "min_bin": TRAP_SIGNAL_BIN + 5,
        "max_bin": N_FFT - 1,
        "snr_threshold": 7.0,
        "trap_signal_bin": TRAP_SIGNAL_BIN,
        "trap_signal_power": TRAP_SIGNAL_POWER,
        # "modulate": False,
        # "sigma_threshold": 0., 
        # "neighborhood_radius": 0,  
        # "amp": 0.,
        # "period": 1., 
        # "phase": 0.,
    },
    "ltf": {
        "min_frequency_hz": 100e6,
        "max_frequency_hz": 2400e6,
        "frequency_acceptance_hz": 8e5,
        "time_gap_tolerance_s": 1e-4,
        "initial_frequency_acceptance_hz": 0.0,
        "initial_time_acceptance_s": 0.0,
        "initial_slope_hz_per_s": 3.0e8,
        "min_slope_hz_per_s": 0.0,
        "rel_slope_diff_to_expand_hz_per_s": 0.2,
        "n_slope_slices": 5,
        "min_points": 8,
        "max_points": int(1e8),
    },
}

class Config:
    def __init__(self, config_dict : dict[str, dict] | None = None):
        self.config_dict = sanitize(_base_config)
        if config_dict is not None:
            self.update(config_dict)

    def __getattr__(self, name):
        """
        Allow dot-accessing each processor's config 
        e.g. Config.DAQ = Config.config_dict["DAQ"], etc.
        """
        if name in self.config_dict.keys():
            return self.config_dict[name]
        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")
    
    def update(self, update_dict : dict[str, dict]):
        """
        Update keys in a dict with a smaller config
        Does not touch any keys not included in 
        """
        update_dict = sanitize(update_dict)
        for module_name, module_dict in update_dict.items():
            target = self.config_dict[module_name]# self.config_dict.setdefault(module_name, {})
            for param_name, value in module_dict.items():
                target[param_name] = value
        return self.config_dict

    def reset(self):
        """
        Set config dict back to _base_config
        """
        self.config_dict = sanitize(_base_config)

    def load(self, filepath: str | Path):
        """
        Load a config from a .json or .yaml file
        """
        p = Path(filepath)
        loaded = {}
        if p.suffix == ".json":
            loaded = _load_json(p)
        elif p.suffix == ".yaml":
            loaded = _load_yaml(p)
        else:
            raise ValueError(f"Unsupported config file extension: {p.suffix}")
        self.update(loaded)

    def dump(self, filepath: str | Path):
        """
        Save a config to a .json or .yaml file
        """
        self.config_dict = sanitize(self.config_dict)
        p = Path(filepath)
        suffix = p.suffix
        if suffix == ".json":
            _save_json(self.config_dict, p)
        elif suffix == ".yaml":
            _save_yaml(self.config_dict, p)
        else:
            raise ValueError(f"Unsupported config file extension: {p.suffix}")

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

