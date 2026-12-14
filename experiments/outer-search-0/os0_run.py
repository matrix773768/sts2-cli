"""Fixed public-key pools and the frozen TP8 Q/S/D full proof scheduler."""
from os0_roots import *
import tp8_run
import affinity_run


def schedule(root, fold, k):
    # Distinct streams for the boss world and the internal policy sampling tape.
    public=root["root"]
    digest=order("actor",public,fold,k)
    # The first 32 bits collided with another root's policy stream on preflight.
    # Resolution is bound to the full public hash, never the physical seed.
    start=8 if digest=="0d9a24eb7d0d85ff3c657e15bab952d992d64982258f6c7e84a4b7127869ce97" else 0
    return (int(order("move",public,fold,k)[:16],16),int(digest[start:start+8],16))


def query(root,option,fold,k):
    key,actor=schedule(root,fold,k)
    choice=root["choices"][option]
    return actor,dict(act2_standard=True,prefix=choice["tape"],enc=root["boss"],hp="actual",
        key=key,os0_origin=root["seed"],os0_move=choice["move"],rep22_progress=True)


def plan(path,roots,lo,hi,options=None):
    cases=[]
    assert len({r["seed"] for r in roots})==len(roots)
    assert len({r["root"] for r in roots})==len(roots)
    keys=set()
    for r in roots:
        for fold in (0,1):
            for k in range(lo,hi):
                key,actor=schedule(r,fold,k)
                assert key not in keys
                keys.add(key)
                for i in (range(len(r["choices"])) if options is None else options):
                    choice=r["choices"][i]
                    _,q=query(r,i,fold,k)
                    # Account for the move to floor 31. Any unverified resource change stops publication.
                    source=dict(choice["state"],floor=31)
                    cases.append(dict(id=len(cases),act=2,tier="Boss",option=i,origin=r["seed"],fold=fold,k=k,
                        menu=dict(seed=actor,tape=r["choices"][0]["tape"][:-1]),
                        scenario=dict(encounter=r["boss"],mode="actual",key=key),study_query=q,source=source))
    template=read(TP8/"capacity-mixed/panel.json.gz")
    base={k:template[k] for k in ("binary","proof","policy")}
    assert not path.exists()
    save(path,dict(**base,cases=cases))
    print("planned",path.name,len(cases),flush=True)


def run(name):
    safe()
    path=ROOT/"plans"/(name+".json.gz")
    plan_ref=pin(path)
    assert read(ROOT/"start.json")["policy"]==sha256(POLICY.read_bytes()).hexdigest()
    manifest={kind:ROOT/TAGS[kind]/"artifact.json" for kind in TAGS}
    for kind in TAGS:
        binary(kind)
    original_read=tp8_run.read
    run_home=ROOT/"battles"/name
    def load(p):
        if p==TP8/"os0-panel/panel.json.gz":
            return read(path)
        return original_read(p)
    def isolated(args,**kwargs):
        command=kwargs["extra_command"]
        for option,replacement in [("--pool-artifact",manifest["q"]),("--study-proof-artifact",manifest["s"]),("--study-panel",path)]:
            command[command.index(option)+1]=str(replacement)
        kwargs.update(root=ROOT/"battles",cap=13_000_000_000)
        safe()
        fixed(ROOT/"dispatch"/(name+".json"),dict(plan=plan_ref,engines={k:pin(v) for k,v in manifest.items()},
                options=command, start=datetime.now(TZ).isoformat()))
        affinity_run.run_campaign(args,**kwargs)
    old=SystemMonitor.sample
    def guarded(monitor):
        sample=old(monitor)
        if sample["free_bytes"]<WARNING and not (ROOT/"warning.json").exists():
            save(ROOT/"warning.json",sample)
            print("180 GB warning",sample["free_bytes"],flush=True)
        if sample["power"]["ac"]!=1 or sample["free_bytes"]<=FLOOR:
            if not (ROOT/"stop.json").exists():
                save(ROOT/"stop.json",sample)
            if run_home.exists() and not (run_home/"stop.json").exists():
                save(run_home/"stop.json",sample)
        return sample
    SystemMonitor.sample=guarded
    tp8_run.read=load
    tp8_run.run_campaign=isolated
    deadline=datetime.now(TZ)+timedelta(minutes=120)
    sys.argv=[sys.argv[0],name,"o96","mechanism","--input","os0-panel","--deadline",deadline.isoformat()]
    tp8_run.main()


if __name__=="__main__":
    run(sys.argv[1])
