import numpy as np
from tqdm import tqdm, trange

class LongTrackFinder:
    def __init__(
            self,
            # Config,
            min_frequency = 100e6,
            max_frequency = 2400e6,
            frequency_acceptance: float = 8e5,
            time_gap_tolerance: float = 0.0005,
            initial_slope: float = 3.0e8,
            rel_slope_diff_to_expand: float = 0.2,
            n_slope_slices: int = 5,
            min_points: int = 8,
            max_points: int = int(1e8),
            min_slope: float = -1e10,
        ):

        # CONFIGURE
        # TODO: Load parameters from Config, and get rid of this if True (just for indenting)
        if True:
            self.min_frequency = min_frequency
            self.max_frequency = max_frequency
            # TODO: set these as configuration options, and min/max_bin overrides 
            #       min/max_frequency
            self.min_bin = 301
            self.max_bin = 8191
            #
            self.freq_bin_width = 2400e6 / 8192.
            self.time_bin_width = 8192. / 2400e6
            self.slope_scale = self.freq_bin_width / self.time_bin_width

            self.rel_slope_diff_to_expand = rel_slope_diff_to_expand
            self.frequency_acceptance = frequency_acceptance
            self.time_gap_tolerance = time_gap_tolerance
            self.time_gap_tol_bins = time_gap_tolerance / self.time_bin_width

            self.min_points = min_points
            self.max_points = max_points
            self.min_slope = min_slope
            self.initial_slope = initial_slope

            self.n_slope_slices = n_slope_slices

        # track candidates
        self.candidates = []

        self.done = False

    def execute(self, DiscrimSpectrum):
        self.DiscrimSpectrum = DiscrimSpectrum
        if self.done:
            return
        if not self.DiscrimSpectrum.done:
            return

        self.points = DiscrimSpectrum.points

        self.points["in_track"] = False
        for slice_j in trange(np.max(DiscrimSpectrum.points["j"])):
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
        slope = self.initial_slope

        last_point = start_point
        last_i = last_point["i"]
        last_j = last_point["j"]
        track_points_idx = [start_point_idx]

        for j in range(initial_j, len(self.DiscrimSpectrum.indptr) - 1):

            if (j - last_j) > self.time_gap_tol_bins:
                break

            new_points_idx = self.find_points_in_acceptance(last_i, last_j, j, slope)

            if len(new_points_idx):
                track_points_idx.extend(new_points_idx)
                last_point = self.points[new_points_idx[-1]]
                last_i = last_point["i"]
                last_j = last_point["j"]
                if j - initial_j >= self.n_slope_slices:
                    slope_points_idx = track_points_idx[-self.n_slope_slices:]
                    slope_points = self.points[slope_points_idx]
                    if len(slope_points):
                        slope = self.slope_calc(slope_points)

        return track_points_idx


    def find_points_in_acceptance(self, last_i, last_j, j, slope):
        """
        return global indices of candidate points in slice j in the acceptance
        region of a track point with a given local slope
        """
        start = self.DiscrimSpectrum.indptr[j]
        end = self.DiscrimSpectrum.indptr[j+1]

        slice_points = self.points[start:end]

        if len(slice_points) == 0:
            return np.empty(0)

        predicted_i = (
            last_i + 
            slope * (j - last_j) / self.slope_scale
        )

        radius = self.frequency_acceptance / self.freq_bin_width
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
        # TODO: fill out the rest
        return True

    def slope_calc(self, points):
        """
        Exponentially weighted least squares fit to get slope from track points
        """

        if len(points) < 2:
            return self.initial_slope

        # j = time index (x), i = freq axis (y)
        x = np.asarray([p["j"] for p in points], dtype=float)
        y = np.asarray([p["i"] for p in points], dtype=float)

        last_j = x.max()
        weights = np.exp(-(last_j - x) / self.n_slope_slices)

        x_avg = np.average(x, weights=weights)
        y_avg = np.average(y, weights=weights)

        numerator = np.sum(weights * (x - x_avg) * (y - y_avg))
        denominator = np.sum(weights * (x - x_avg)**2)

        if denominator == 0:
            return self.initial_slope

        return (numerator / denominator) * self.slope_scale

