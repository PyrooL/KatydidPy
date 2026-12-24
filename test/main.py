from pathlib import Path

import matplotlib.pyplot as plt

from katydid.Config import Config
from katydid.SpecProcessor import SpecProcessor
from katydid.SpeckProcessor import SpeckProcessor
from katydid.VariableSpectrumDiscriminator import VariableSpectrumDiscriminator
from katydid.LongTrackFinder import LongTrackFinder

config_dict = {
    "discrim": {
        "snr_threshold" : 7,
    },
    "ltf": {
        "time_gap_tolerance_s": 1.0e-4,
    },
}

TEST_DIR = Path(__file__).resolve().parent

def main():
    config = Config(config_dict)
    sp = SpecProcessor(filenames = [
        TEST_DIR / "Freq_data_2026-08-10-19-06-04-766_0.spec",
        TEST_DIR / "Freq_data_2026-08-10-19-06-04-766_1.spec",
    ])
    spk = SpeckProcessor(config, filenames = [
        TEST_DIR / "Freq_data_2026-05-07-18-45-17-986_0.speck",
        TEST_DIR / "Freq_data_2026-05-07-18-45-17-986_1.speck",
    ])
    vsd = VariableSpectrumDiscriminator(config)
    ltf = LongTrackFinder(config)

    make_intermediate_plots = True

    sp.execute()
    if make_intermediate_plots:
        plt.plot(sp.mean)
        plt.show()

    spk.execute()
    if make_intermediate_plots:
        plt.imshow(spk.spec[:, :5000], origin='lower', aspect='auto')
        plt.show()

    vsd.execute(sp, spk)
    ltf.execute(vsd)

    if make_intermediate_plots:
        breakpoint()
        for track in ltf.candidates:
            track_points = vsd.points[track]
            p0 = track_points[0]
            p1 = track_points[-1]
            p0x, p0y = p0["j"], p0["i"]
            p1x, p1y = p1["j"], p1["i"]
            plt.figure()
            plt.imshow(
                spk.spec[p0y-50:p1y+50,p0x-50:p1x+50], 
                extent = (p0x-50, p1x+50, p0y-50, p1y+50),
                origin='lower', aspect='auto'
            )
            plt.plot(track_points["j"], track_points["i"])
            plt.show()

    breakpoint()

if __name__ == "__main__":
    main()
