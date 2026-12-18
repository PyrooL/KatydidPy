# from scipy.sparse import coo_matrix, csc_matrix # TODO
import numpy as np

class SpeckProcessor:
    """
     - filename: string -- Spec filename to use
        (will take priority over "filenames")
     - filenames: array of strings -- Spec filenames to use
        ("filename" will take priority over this)
    """
    def __init__(
            self, 
            # Config,
            filename = None,
            filenames = None,
            n_freq_bins = 8192,
            freq_min = 0.,
            freq_max = 2400e6,
            ROACH_FFT_avg = 2, # number of sequential FFTs averaged on the DAQ before output to *.spec
            spec_freq_avg = 1, # number of freq bins to average (for improving SNR with nonzero df/dt)
            ):

        # self.Config = Config
        if filename is not None:
            self.filenames = [filename]
        elif filenames is not None:
            self.filenames = filenames
        else:
            raise TypeError("Missing required .speck filename(s)")

        self.n_freq_bins = n_freq_bins
        self.freq_min = freq_min
        self.freq_max = freq_max
        self.ROACH_FFT_avg  = ROACH_FFT_avg
        self.spec_freq_avg = spec_freq_avg

        self.loaded = False
        self.done = False

    def execute(self):
        print("Executing: SpeckProcessor")
        if self.done:
            return
        if not self.loaded:
            print("  load()")
            self.load()
        # do stuff?
        print("  calculate_times()")
        self.calculate_times()
        self.done = True

    def calculate_times(self):
        time_bin_width = self.ROACH_FFT_avg * self.n_freq_bins / 2400e6
        self.time_in_run_c = (0.5 * np.arange(self.spec.shape[1])) * time_bin_width
        self.time_in_acq_c = (0.5 * np.arange(self.spec.shape[1])) * time_bin_width # TODO: acq time

    def load(self):
        """
        Load data from spec files into dense spec array
        May not be necessary to store full dense array in memory.
        """
        if self.loaded:
            return
        for f in self.filenames:
            if not f.endswith(".speck"):
                raise ValueError(f"Invalid file extension: {f}")
        self.spec = np.concatenate([_speck_to_array(f) for f in self.filenames], axis = 0)
        self.loaded = True


def _speck_to_array(
    speck_path,
    nFFT=8192,
    slices=-1,
    start_packet=0,
    headerSize=32,
):
    spec_array = []
    dtype = np.dtype("B")
    n_bins = nFFT // 2

    try:
        for _, _, bins, powers in _read_speck_packets(
            speck_path,
            nFFT=nFFT,
            slices=slices,
            start_packet=start_packet,
            headerSize=headerSize,
        ):
            time_slice = np.zeros(n_bins, dtype=dtype)
            time_slice[bins] = powers
            spec_array.append(time_slice)
    except IOError as e:
        print("Error While Opening the file!")
    return np.array(spec_array, dtype=dtype).T

def _speck_to_coo(speck_path, nFFT=8192, slices=-1, start_packet=0, headerSize=32):
    data = []
    rows = []
    cols = []

    try:
        for _, packet_index, bins, powers in _read_speck_packets(
            speck_path,
            nFFT=nFFT,
            slices=slices,
            start_packet=start_packet,
            headerSize=headerSize,
        ):
            data.extend(powers)
            rows.extend(bins)
            cols.extend([packet_index] * len(bins))
    except IOError as e:
        print("Error While Opening the file!")
        
    dtype = np.dtype("B")
    data = np.asarray(data, dtype = dtype)
    rows = np.asarray(rows, dtype = np.intp)
    cols = np.asarray(cols, dtype = np.intp)
    coo = (rows, cols)
    return (data, coo)
    # n_bins = nFFT // 2
    # n_packets = max(cols) - min(cols)
    # spec_coo = coo_matrix(
    #     (data, coo), 
    #     shape = (n_bins, n_packets), 
    #     dtype = dtype
    # )
    # return spec_coo

def _speck_to_csc(speck_path, nFFT=8192, slices=-1, start_packet=0, headerSize=32):
    data = []
    indices = []
    indptr = [0]

    try:
        for _, _, bins, powers in _read_speck_packets(
            speck_path,
            nFFT=nFFT,
            slices=slices,
            start_packet=start_packet,
            headerSize=headerSize,
        ):
            data.extend(powers)
            indices.extend(bins)
            indptr.append(indptr[-1] + len(bins))
    except IOError as e:
        print("Error While Opening the file!")
        
    dtype = np.dtype("B")
    data = np.asarray(data, dtype = dtype)
    indices = np.asarray(indices, dtype = np.intp)
    indptr = np.asarray(indices, dtype = np.intp)
    return (data, indices, indptr)
    # n_bins = nFFT // 2
    # n_packets = len(indptr) - 1
    # spec_csc = csc_matrix(
    #     (data, indices, indptr), 
    #     shape = (n_bins, n_packets), 
    #     dtype = dtype
    # )
    # return spec_csc


def _read_speck_packets(
    speck_path,
    nFFT=8192,
    slices=-1,
    start_packet=0,
    headerSize=32,
):
    """
    Generator which yields (header, packet_index, bin_indices, powers) for each 
    selected packet.
    """

    if nFFT != 8192:
        raise ValueError("nFFT != 8192 not currently supported")

    raw_data = np.fromfile(speck_path, dtype=np.uint8)

    n_bins = nFFT // 2
    data_size = len(raw_data)
    packet_index = 0
    i = 0

    while i < data_size:
        if slices != -1 and packet_index - start_packet >= slices:
            break

        header = raw_data[i:i+headerSize]
        i += headerSize

        if i > data_size:
            raise ValueError("Incomplete packet header")

        bins = []
        powers = []

        while True:
            if i + 3 > data_size:
                raise ValueError("Incomplete packet data")
            bin_num = int(raw_data[i]) * 2**8 + int(raw_data[i+1])
            power = int(raw_data[i+2])
            i += 3

            if bin_num == 0 and power == 0:
                break
            if not (0 <= bin_num <= n_bins):
                raise ValueError(f"Invalid frequency bin: {bin_num}")
            if power > 0:
                bins.append(bin_num)
                powers.append(power)

        if packet_index >= start_packet:
            yield (
                header,
                packet_index - start_packet,
                np.asarray(bins, dtype=np.intp),
                np.asarray(powers, dtype=np.uint8),
            )

        packet_index += 1

