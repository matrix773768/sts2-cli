"""Opt-in adapter for the versioned independent BUILD verifier."""
from time import perf_counter

from chance_runtime import Proof
from op_paths import read


class NativeBuildProof(Proof):
    def __init__(self, exe, *, cache=True, meters=False):
        super().__init__(exe,False)
        self.cache=cache
        self.meters=meters
        self.receipts=[]

    def check(self,jobs):
        if not jobs:
            return []
        prepared=[j | {"perf21_cache":self.cache,"perf21_profile":self.meters} for j in jobs]
        started=perf_counter()
        result=super().check(prepared)
        if self.meters:
            meters=read(self.work/"perf21.json")
            meters["rpc_s"]=perf_counter()-started
            meters["jobs"]=len(prepared)
            self.receipts.append(meters)
        return result
