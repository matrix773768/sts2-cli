"""Measure feature generation on identical developer records, including the training inventory IDs."""
import fit_value as fit
from identity import *

def check():
    fit.encode.DATA=DATA/"g1"
    times=[0.,0.];counts={}
    for split,order in (("dev",[0,1]),("train",[1,0])):
        outputs={};tables={}
        for variant in order:
            inv=(fit.Inventory,fit.ReusableInventory)[variant]()
            start=time.process_time()
            outputs[variant]=fit.encode.load(split,inv,384)
            times[variant]+=time.process_time()-start;tables[variant]=inv.table
        assert outputs[0]==outputs[1] and tables[0]==tables[1]
        counts[split]=dict(fights=len(outputs[0][3]),C=len(outputs[0][1]),feature_rows=len(tables[0]))
    write(OUT/"value-training-rows-parity.json",dict(enabled=times[1]<times[0],cpu_seconds=times,panels=counts,
        parity="Every inventory entry, boundary row ID, MC target, provenance entry and battle ID exactly equal."))

if __name__=="__main__":check()
