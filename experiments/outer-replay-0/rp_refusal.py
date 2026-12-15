"""Reproduce the native refusal without admitting the unexecuted action."""
from rp_lab import *
from rp_run import put


def main(tag):
    source=JOB/"failures/30412-1797312042067593600.json.gz"
    raw=read(source)
    assert raw["seed"]==1726755889
    requests=iter(raw["requests"])
    def replay(req):
        answer=next(requests)
        assert answer["request"]==sig(req)
        return answer["choice"],answer
    path=JOB/"reproduction"/tag
    lab=ReplayLab("build3",path/"runtime")
    try:
        r=lab.play(raw["seed"],replay,raw["options"]["audit_force"],False)
        assert next(requests,None) is None
        w=r["world"]
        assert r["status"]==raw["world"]["status"]=='Unresolved("CrystalSphereDigMenu")'
        for k in ("tape","steps","ov_end","attempted_tape","attempted_rows","settled"):
            assert w[k]==raw["world"][k]
        assert r["verified"] and len(w["tape"])==410
        print(put(path/"refusal.json.gz",dict(raw=pin(source),record=r)))
    finally:
        lab.close()


if __name__=="__main__":
    main(sys.argv[1])
