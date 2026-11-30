"""Contemporary repetitions of the two published REP-3D CPU configurations."""
import sys
from types import SimpleNamespace

import torch
from paths import ROOT, OUT, NATIVE
import throughput

if __name__=="__main__":
    if torch.version.cuda is not None:
        raise RuntimeError("run with the original CPU interpreter")
    mode=sys.argv[1]
    throughput.OUT=OUT
    throughput.SCRATCH=ROOT
    label="cpu-"+mode
    throughput.trial(SimpleNamespace(label=label,mode=mode,threads=4 if mode=="B2" else 1,
                     workers=1,micro=384 if mode=="B2" else 192,exe=NATIVE,
                     updates=5,fixed=False,unique_bags=False,resume=False))
