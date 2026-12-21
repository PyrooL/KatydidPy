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

def main():
    config = Config(config_dict)
    sp = SpecProcessor(filenames = [
        "Freq_data_2026-08-10-19-06-04-766_0.spec",
        "Freq_data_2026-08-10-19-06-04-766_1.spec",
    ])
    spk = SpeckProcessor(filenames = [
        "Freq_data_2026-05-07-18-45-17-986_0.speck",
        "Freq_data_2026-05-07-18-45-17-986_1.speck",
    ])
    vsd = VariableSpectrumDiscriminator(config)
    ltf = LongTrackFinder(config)


    sp.execute()
    spk.execute()
    vsd.execute(sp, spk)
    ltf.execute(vsd)
    breakpoint()

if __name__ == "__main__":
    main()
