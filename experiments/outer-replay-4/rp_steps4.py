"""Post hoc lineage diagnostic, never a new independent selection or claim of causality."""
from domain4 import *
from rp_assess3 import run_fold,spec,ProcessPoolExecutor,pin,put


def run(n):
    root=JOB/"chain/steps"
    path=root/"cohort.json"
    if not path.exists():
        parent=JOB/"audit/branch/X-1813772708.json.gz"
        t=read(parent)["rows"]
        chain=[35]
        while t[chain[-1]]["origin"] is not None:
            chain.append(t[chain[-1]]["origin"])
        assert chain==[35,29,25,22,14,13,6,5,0]
        ids=[6,13,25,29]
        assert all(t[i]["inside"] and t[i].get("marks") for i in ids)
        print(put(path,dict(time=now().isoformat(),owner=pin(parent),ancestry=chain,code=sha(HERE/"rp_steps4.py"),
                subjects={"X-1813772708":[spec(t[i]) for i in ids]},n=24,
                note="after discovery of X35. Reuse branch refresh keys to isolate smith and two route changes.")),flush=True)
    if not n:
        return
    cfg=read(path)
    assert cfg["code"]==sha(HERE/"rp_steps4.py")
    with ProcessPoolExecutor(max_workers=n) as pool:
        run_fold(pool,"steps","rp4-branch","refresh",cfg["n"],cfg["subjects"],root)
    print(put(root/"complete.json",dict(cohort=pin(path),folds=[pin(root/"refresh.json.gz")])),flush=True)


if __name__=="__main__":
    check()
    verify_backend()
    run(int(sys.argv[1]))
