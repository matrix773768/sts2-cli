"""Check whole-run conditional and paired statistics using pre-confirmation calibration worlds."""
from natural_runs import *

def check():
    stage="calibration-pool";keys=["A","B"];analyze(stage,keys)
    result=load(OUT/(stage+"-metrics.json"))
    rows=load(LOG/(stage+"-paired-worlds.json.gz"))
    delta=[]
    for k in keys:
        actual=[r[k] for _,r in rows];reached=[r for r in actual if r["reached"]]
        expected=sum(r["boss_win"] for r in reached)/len(reached);delta.append(expected)
        assert result["arms"][k]["conditional_boss_estimate"]["mean"]==expected
    assert result["pairs"]["B-A"]["conditional_boss"]["mean"]==delta[1]-delta[0]
    check=estimate(ratio(0,0),ratio([0,1,0],[0,1,0]))
    assert check==dict(mean=None,ci95=[1.,1.],valid_resamples=1)
    absent=estimate(ratio(0,0),ratio([0,0],[0,0]))
    assert absent==dict(mean=None,ci95=[None,None],valid_resamples=0)
    dump(OUT/"whole-statistics-check.json",dict(matched_actual_worlds=len(rows),paired_conditional=True,missing_denominator=True))

if __name__=="__main__":check()
