Translating the [Katydid](https://github.com/Helium6CRES/katydid/) analysis core used by He6-CRES into Python. 

Some differences:
 - I'm avoiding recreating the Katydid signals and slots system in favor of more standard Python OOP. 
 - Improved on the KTDiscrimPoints1D system by indexing sparse matrices in Compressed Sparse Column (CSC) format

Current status:
 - Ported SpecProcessor and SpeckProcessor
 - Ported VariableSpectrumDiscriminator
 - Ported LongTrackFinder (with minor modifications to the algorithm)
 - Ported ROOTTreeWriter

To-do:
 - TrapOn segmenting/time_in_acq_c functionality (i.e. RFSlewToVec under a new name)
 - EventBuilder
 - DBSCAN
 - Migrate from ROOT trees to HDF5 for intermediate data storage (no point in using ROOT if our analysis is done in a different language)
 - In-progress: unified analysis configuration interface like the existing .yaml file system

Requirements:
 - numpy
 - scipy>=1.18
 - uproot
 - tqdm
 - pyyaml
