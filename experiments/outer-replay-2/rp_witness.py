"""Cold verification. Force only verified outside decisions, never combat actions."""
from rp_labs import *
from rp_probe import fixed
from rp_chain import point


def verify_one(tag,path):
    t=read(path)
    key=path.parent.parent.name+"-"+path.parent.name+"-"+path.name.split(".")[0]
    h=JOB/"witness"/tag/key
    if (h/"confirmed.json").exists():
        return
    orig=old_record(t["file"])
    assert orig["identity"]==FIX and orig["status"]=="Victory" and orig["verified"]
    w=orig["world"]
    lab=Lab2(h/str(time.time_ns()),FIX)
    try:
        r=fixed(lab,orig["seed"],w)
        assert r["status"]=="Victory" and trace_state(w)==trace_state(r["world"])
        assert label(r)==label(orig) and len(label(r))==2
        assert all(f["won"] for f in label(r))
        assert point(w)["ov_pre"]==point(r["world"])["ov_pre"]
        assert r["finish_guard"]==orig["finish_guard"]
        p=put(h/"replay.json.gz",r)
        print(put(h/"confirmed.json",dict(arm=t["arm"],seed=t["seed"],index=t["index"],cpu=t["cpu"],
            inside=t["inside"],original=pin(path),evidence=p,trace=trace_state(w),identity=FIX,
            immutable=t["file"],status="Victory",marks=label(r),cost=r["cpu_run"]+r["cpu_proof"])),flush=True)
    finally:
        lab.close()


if __name__=="__main__":
    check()
    verify_backend()
    tag=sys.argv[1]
    for file in sorted((JOB/"study"/tag).glob("*/*/*.receipt.json")):
        if read(file)["status"]=="Victory":
            verify_one(tag,file)
