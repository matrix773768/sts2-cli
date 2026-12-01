from freeze import *
from session import develop,save
from online_pool import fingerprint
if __name__=="__main__":
    base=OUT/"best-fork"
    cp=load(base/"latest.pt")
    frozen=load(RUN/"best.pt")
    assert cp["state"]["total"]==7962624
    fields=["model","optimizer","rng","choose","cpu_rng","cuda_rng","pool_rng","bank"]
    checked={k:fingerprint(cp[k]) for k in fields}
    assert all(checked[k]==fingerprint(frozen[k]) for k in fields)
    for k,v in frozen["state"].items():
        if k not in ("elapsed","parent"):
            assert fingerprint(cp["state"][k])==fingerprint(v),k
    assert sha(base/"capacity.bin")==cp["weights"]==frozen["weights"]
    workers=Workers(EXE,EXP.parent,base,4)
    try:
        workers.publish()
        dev=develop(workers)
        old=cp["state"]["evals"][-1]
        assert dev["episodes"]==old["episodes"] and len(dev["episodes"])==96
        save(HERE/"deployment.json",dict(episodes=96,weight=cp["weights"],hashes=checked,episode_hash=fingerprint(dev["episodes"]),
             updates=cp["state"]["update"],effective=cp["state"]["total"],old_cp=sha(RUN/"best.pt"),migrated_cp=sha(base/"latest.pt")))
    finally:workers.close()
