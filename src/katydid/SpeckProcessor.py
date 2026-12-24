from pathlib import Path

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
            config,
            filename : str | Path = None,
            filenames : list[str | Path]= None,
            ):

        if filename is not None:
            self.filenames = [Path(filename)]
        elif filenames is not None:
            self.filenames = [Path(f) for f in filenames]
        else:
            raise TypeError("Missing required .speck filename(s)")

        self.config = config
        for k, v in config.speck.items():
            print(f"Configuring {self.__class__.__name__}: {k} = {v}")
            setattr(self, k, v)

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
        self.done = True

    def load(self):
        """
        Load data from spec files into dense spec array
        May not be necessary to store full dense array in memory.
        """
        if self.loaded:
            return
        for f in self.filenames:
            if not f.suffix == ".speck":
                raise ValueError(f"Invalid file extension: {f}")
        self.spec = np.concatenate(
            [_speck_to_array(f) for f in self.filenames],
            axis = 0, 
            dtype = np.uint8,
        )
        self.loaded = True


def _speck_to_array(
    speck_path,
    nFFT=8192,
    slices=-1,
    start_packet=0,
    headerSize=32,
):
    spec_array = []
    n_bins = nFFT // 2

    try:
        for _, _, bins, powers in _read_speck_packets(
            speck_path,
            nFFT=nFFT,
            slices=slices,
            start_packet=start_packet,
            headerSize=headerSize,
        ):
            time_slice = np.zeros(n_bins, dtype=np.uint8)
            time_slice[bins] = powers
            spec_array.append(time_slice)
    except IOError as e:
        print("Error While Opening the file!")
    return np.array(spec_array, dtype=np.uint8).T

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
        
    data = np.asarray(data, dtype = np.uint8)
    rows = np.asarray(rows, dtype = np.intp)
    cols = np.asarray(cols, dtype = np.intp)
    coo = (rows, cols)
    return (data, coo)
    # n_bins = nFFT // 2
    # n_packets = max(cols) - min(cols)
    # spec_coo = coo_matrix(
    #     (data, coo), 
    #     shape = (n_bins, n_packets), 
    #     dtype = np.uint8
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
        
    data = np.asarray(data, dtype = np.uint8)
    indices = np.asarray(indices, dtype = np.intp)
    indptr = np.asarray(indices, dtype = np.intp)
    return (data, indices, indptr)
    # n_bins = nFFT // 2
    # n_packets = len(indptr) - 1
    # spec_csc = csc_matrix(
    #     (data, indices, indptr), 
    #     shape = (n_bins, n_packets), 
    #     dtype = np.uint8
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

