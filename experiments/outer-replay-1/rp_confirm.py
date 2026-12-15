"""Cold replay from seed. Only out-of-combat choices are supplied by the witness."""
from cradle import *
from rp_run import *
from rp_probe import fixed
from rp_marks import label


def confirm(tag,source):
    check()
    verify_backend()
    h=JOB/"confirm"/tag
    h.mkdir(parents=True,exist_ok=False)
    src=JOB/source
    launch=put(h/"plan.json",dict(source=pin(src),code=sha(HERE/"rp_confirm.py"),backend=pin(JOB/VERSION/"backend.json")))
    r=read(src)
    w=r["world"]
    assert r["status"]=="Victory" and r["verified"] and label(r)[-1]["won"]
    lab=ReplayLab(VERSION,h/"runtime")
    try:
        start=lab.cpu()
        cold=fixed(lab,r["seed"],w)
        assert cold["status"]=="Victory" and label(cold)==label(r)
        seq=[f for f in w["settled"] if f["boss"]]
        assert [f["boss"] for f in seq]==[1,2,3,4] and all(f["win"] for f in seq)
        new=cold["world"]
        assert new["rr_entries"]==w["rr_entries"]
        assert [t["rp_rng"] for t in new["rows"]]==[t["rp_rng"] for t in w["rows"]]
        record=put(h/"cold.json.gz",cold)
        report=dict(plan=launch,ref=record,seed=r["seed"],status=cold["status"],trace=sig(w["tape"]),
                    bosses=[[f[k] for k in ("enc","entry","hp","potions")] for f in seq],
                    steps=len(w["tape"]),fights=len(w["settled"]),cpu=lab.cpu()-start,at=now().isoformat())
        print(put(h/"complete.json",report),report,flush=True)
    finally:
        lab.close()


if __name__=="__main__":
    confirm(*sys.argv[1:])
