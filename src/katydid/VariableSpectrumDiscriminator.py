import numpy as np

DiscrimPoint = np.dtype([
    ("i", np.int32),
    ("j", np.int32),
    ("value", np.complex64),
    ("power", np.float32),
    ("time_in_run_c", np.float64),
    ("time_in_acq_c", np.float64),
    #("noise_mean", np.float32),
    #("noise_tau", np.float32),
    #("noise_variance", np.float32),
    #("threshold", np.float32),
    ("in_track", np.bool_),
])

class VariableSpectrumDiscriminator:
    def __init__(
            self,
            min_bin: int = 301,
            max_bin: int = 8191,
            snr_threshold_power: float = 7.,
            #modulate: bool = False,
            #sigma_threshold: float = 5,
            # neighborhood_radius: int = 0,
            # amp: float = 0.,
            # period: float = 1.,
            # phase = 0.,
            ):
        self.min_bin = min_bin
        self.max_bin = max_bin

        self.snr_mode = snr_threshold_power > 0
        self.snr_threshold_power = snr_threshold_power

        # self.sigma_threshold = sigma_threshold
        # self.neighborhood_radius = neighborhood_radius
        # self.modulate = modulate
        # self.amp = amp
        # self.period = period
        # self.phase = phase

        self.points = []
        self.done = False

    def execute(self, spec, speck):
        if self.done:
            return

        if not (spec.done and speck.done):
            raise RuntimeError("Not done loading data!")

        print("Executing: VariableSpectrumDiscriminator")

        noise_mean = spec.mean
        noise_variance = spec.variance
        noise_tau = spec.tau
        threshold = self.snr_threshold_power * noise_tau
        threshold = np.clip(threshold, 1e-12, None)

        sparse_spec = speck.spec
        print(f"  Number of points before: {np.count_nonzero(sparse_spec)}")

        sparse_power = (
            sparse_spec if not np.iscomplexobj(sparse_spec) 
            else np.abs(sparse_spec) ** 2
        )

        indptr = [0] # index first point in each slice in 1d list of points
        slices = []
        for j, spectrum in enumerate(sparse_spec.T):
            indices = np.flatnonzero(sparse_power[:, j] >= threshold)
            new_points = np.empty(len(indices), dtype=DiscrimPoint)
            new_points["i"] = indices
            new_points["j"] = j
            new_points["value"] = spectrum[indices]
            new_points["power"] = sparse_power[indices, j]
            new_points["time_in_run_c"] = speck.time_in_run_c[j]
            new_points["time_in_acq_c"] = speck.time_in_acq_c[j]
            slices.append(new_points)
            indptr.append(indptr[-1] + len(indices))
        self.points = np.concatenate(slices)
        self.indptr = np.asarray(indptr, dtype=np.int32)

        print(f"  Number of points after: {len(self.points)}")
        self.done = True

    def get_points_in_slice(self, j):
        """
        Returns points in slice j, using CSC-style indexing for fast access
        """
        if j > len(self.indptr):
            print("Warning: attempting to a slice out of range!")
            return []
        idx0, idx1 = self.indptr[j:j+2]
        return self.points[idx0:idx1]



