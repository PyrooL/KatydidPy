from src.katydid.SpecProcessor import SpecProcessor
from src.katydid.SpeckProcessor import SpeckProcessor
from src.katydid.VariableSpectrumDiscriminator import VariableSpectrumDiscriminator
from src.katydid.LongTrackFinder import LongTrackFinder

def main():
    sp = SpecProcessor(filenames = [
        "_test/Freq_data_2026-08-10-19-06-04-766_0.spec",
        "_test/Freq_data_2026-08-10-19-06-04-766_1.spec",
    ])
    spk = SpeckProcessor(filenames = [
        "_test/Freq_data_2026-05-07-18-45-17-986_0.speck",
        "_test/Freq_data_2026-05-07-18-45-17-986_1.speck",
    ])
    vsd = VariableSpectrumDiscriminator(snr_threshold_power = 7)
    ltf = LongTrackFinder(time_gap_tolerance = 1.0e-4)

    sp.execute()
    spk.execute()
    vsd.execute(sp, spk)
    ltf.execute(vsd)
    breakpoint()

if __name__ == "__main__":
    main()
