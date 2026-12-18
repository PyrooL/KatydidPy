import numpy as np
from scipy.interpolate import CubicSpline

class SpecProcessor:
    """
     - filename: string -- Spec filename to use
        (will take priority over "filenames")
     - filenames: array of strings -- Spec filenames to use
        ("filename" will take priority over this)
    """
    def __init__(
            self, 
            filename = None,
            filenames = None,
            n_freq_bins = 8192,
            freq_min = 0.,
            freq_max = 2400e6,
            ROACH_FFT_avg = 2, # number of sequential FFTs averaged on the DAQ before output to *.spec
            spec_freq_avg = 1, # number of freq bins to average (for improving SNR with nonzero df/dt)
            slices = -1,
            ):

        if filename is not None:
            self.filenames = [filename]
        elif filenames is not None:
            self.filenames = filenames
        else:
            raise TypeError("Missing required .spec filename(s)")

        self.freq_bins = np.linspace(freq_min, freq_max, n_freq_bins+1)

        self.ROACH_FFT_avg = ROACH_FFT_avg
        self.slices = slices
        self.n_freq_bins = 8192

        self.done = False

    def execute(self):
        print("Executing: SpecProcessor")
        if self.done:
            return
        print("  load()")
        # avoid storing as a persistent class variable since it's unused outside of accumulating etc
        spec = self.load() 
        print("  data_accumulator()")
        self.data_accumulator(spec)
        print("  gain_variation()")
        self.gain_variation()
        self.done = True

    def load(self):
        """
        Load data from spec files into dense spec array
        May not be necessary to store full dense array in memory.
        """
        spec = np.concatenate([
            _spec_to_array(f, self.n_freq_bins, self.slices) 
            for f in self.filenames], axis=0)
        return spec

    def data_accumulator(self, spec, slices = None):
        """
        DATA-ACCUMULATOR
        Accumulates time slices it receives from spec_processor.
        Outputs single time-averaged noise power spectrum and the variance vs freq.
        Also calculates the true mean noise power τ(f) = 1/log(1+1/μ)
        """
        spec_sliced = spec[:, :slices]
        self.mean = np.mean(spec_sliced, axis=1)
        self.variance = np.var(spec_sliced, axis=1)

        mask = self.mean > 0
        self.tau = np.zeros(len(self.mean))
        self.tau[mask] = 1.0 / np.log1p(1.0/self.mean[mask])

    def gain_variation(self):
        freq_centers = 0.5 * (self.freq_bins[1:] + self.freq_bins[:-1])
        self.mean_spline = CubicSpline(freq_centers, self.mean)
        self.var_spline = CubicSpline(freq_centers, self.variance)
        self.tau_spline = CubicSpline(freq_centers, self.tau)

        
def _spec_to_array(spec_path, nFFT=8192, slices=-1, start_packet = 0, headerSize=32):
    if nFFT == 8192:
        # ==> 2x4096 files
        BYTES_IN_PAYLOAD = nFFT // 2
    else:
        raise ValueError("nFFT != 8192 not currently supported")
    BYTES_IN_PACKET = BYTES_IN_PAYLOAD + headerSize

    offset = start_packet * BYTES_IN_PACKET
    count = -1 if slices == -1 else slices * BYTES_IN_PACKET
    raw = np.fromfile(spec_path, dtype="uint8", count=count, offset=offset)
    spec_array = raw.reshape((-1, BYTES_IN_PACKET))[:, headerSize:]
    return spec_array.T

