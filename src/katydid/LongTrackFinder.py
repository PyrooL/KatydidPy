import numpy as np
from tqdm import trange

class LongTrackFinder:
    def __init__(self, config):
        self.config = config

        ltf_config = self.config.ltf
        for k, v in ltf_config.items():
            print(f"Configuring {self.__class__.__name__}: {k} = {v}")
            setattr(self, k, v)
        # TODO: set these as configuration options, and have min/max_bin overrides
        #       min/max_frequency
        self.min_bin = 301
        self.max_bin = 8191
        #

        daq_config = self.config.DAQ
        self.freq_bin_width_hz = daq_config["bandwidth_hz"] / daq_config["n_FFT"]
        self.time_bin_width_s = daq_config["ROACH_avg"] / self.freq_bin_width_hz

        self.time_gap_tol_bins = self.time_gap_tolerance_s / self.time_bin_width_s
        self.frequency_acceptance_bins = self.frequency_acceptance_hz / self.freq_bin_width_hz
        self.slope_scale_hz_per_s = self.freq_bin_width_hz / self.time_bin_width_s
        self.initial_slope_bins = self.initial_slope_hz_per_s / self.slope_scale_hz_per_s
        self.min_slope_bins = self.min_slope_hz_per_s / self.slope_scale_hz_per_s

        self.done = False

    def execute(self, DiscrimSpectrum):
        if self.done:
            return

        if not DiscrimSpectrum.done:
            return

        print(f"Executing: {self.__class__.__name__}")
        self.candidates = []
        self.DiscrimSpectrum = DiscrimSpectrum
        self.points = DiscrimSpectrum.points

        self.points["in_track"] = False
        for slice_j in trange(len(DiscrimSpectrum.indptr)-1):
            start = DiscrimSpectrum.indptr[slice_j]
            end = DiscrimSpectrum.indptr[slice_j + 1]

            for start_point_idx in range(start, end):
                if not self.points[start_point_idx]["in_track"]:
                    new_track = self.build_track_from_start_point(start_point_idx)
                    if self.is_valid_track(new_track):
                        self.candidates.append(new_track)
                    else:
                        self.points["in_track"][new_track] = False
        self.done = True

    def build_track_from_start_point(self, start_point_idx):
        """
        Super rough implementation for now. Better approach:
        - Get all points within acceptance region (over multiple slices, with a matrix mask)
        - Add each point (if it passes a conditional? SNR? Phase?)
        - Repeat from last point in the array
        """
        start_point = self.points[start_point_idx]
        if start_point["in_track"]:
            return []

        initial_j = start_point["j"]
        slope_bins = self.initial_slope_bins

        last_point = start_point
        last_i = last_point["i"]
        last_j = last_point["j"]
        track_points_idx = []
        # this implementation starts on the same slice as start_point_idx, so
        # it will always include the start point in the first acceptance region.
        # otherwise make track_points_idx = [np.int64(start_point_idx)] and 
        # start from start_point["j"] + 1

        for j in range(initial_j, len(self.DiscrimSpectrum.indptr) - 1):

            if (j - last_j) > self.time_gap_tol_bins:
                break

            new_points_idx = self.find_points_in_acceptance(last_i, last_j, j, slope_bins)

            if len(new_points_idx):
                track_points_idx.extend(new_points_idx)
                last_point = self.points[new_points_idx[-1]]
                last_i = last_point["i"]
                last_j = last_point["j"]
                if j - initial_j >= self.n_slope_slices:
                    slope_points_idx = track_points_idx[-self.n_slope_slices:]
                    slope_points = self.points[slope_points_idx]
                    if len(slope_points):
                        slope_bins = self.slope_calc(slope_points)

        return track_points_idx


    def find_points_in_acceptance(self, last_i, last_j, j, slope_bins):
        """
        return global indices of candidate points in slice j in the acceptance
        region of a track point with a given local slope
        """
        start = self.DiscrimSpectrum.indptr[j]
        end = self.DiscrimSpectrum.indptr[j+1]

        slice_points = self.points[start:end]

        if len(slice_points) == 0:
            return np.empty(0)

        delta_j = j - last_j
        predicted_i = last_i + slope_bins * delta_j

        radius = self.frequency_acceptance_bins
        min_accept = predicted_i - radius
        max_accept = predicted_i + radius

        # boolean mask faster than np.searchsorted binary search with so few points per slice
        valid = (
            (slice_points["i"] >= min_accept)
            & (slice_points["i"] <= max_accept)
            & ~slice_points["in_track"]
        )

        # global indexing in points list instead of returning a copy
        slice_points["in_track"][valid] = True
        global_indices = np.flatnonzero(valid) + start
        return global_indices

    def is_valid_track(self, track_candidate):
        if len(track_candidate) < self.min_points:
            return False
        track_points = self.points[track_candidate]
        if self.slope_calc(track_points) < self.min_slope_bins:
            return False
        # TODO: fill out the rest
        return True

    def slope_calc(self, points):
        """
        Exponentially weighted least squares fit to get slope from track points
        Returns slope in freq bins per time bin. Multiply by Δf/Δt to get in Hz/s
        """

        if len(points) < 2:
            return self.initial_slope_bins

        # j = time index (x), i = freq axis (y)
        x = np.asarray(points["j"])
        y = np.asarray(points["i"])

        last_j = x.max()
        weights = np.exp(-(last_j - x) / self.n_slope_slices)

        x_avg = np.average(x, weights=weights)
        y_avg = np.average(y, weights=weights)

        numerator = np.sum(weights * (x - x_avg) * (y - y_avg))
        denominator = np.sum(weights * (x - x_avg)**2)

        if denominator == 0:
            return self.initial_slope_bins

        return (numerator / denominator)

