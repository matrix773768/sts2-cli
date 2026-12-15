"""The second Lost Coffer refusal happened on another choice in the same physical menu."""
from rp_next import terminal
from rp_guide import Guided,Descendant
from cradle import *
from rp_run import *
import rp_panel


def resume():
    check()
    verify_backend()
    rp_panel.label=terminal
    seed=1812128435
    source=JOB/"seek/bridge"
    cfg=read(source/"plan.json")
    h=JOB/"seek/dig/G"/str(seed)
    h.mkdir(exist_ok=False,parents=True)
    original=JOB/"failures/22756-1797321404497132400.json.gz"
    rejected=read(original)
    assert rejected["seed"]==seed and "Normality" in rejected["error"]
    plan=put(h.parent.parent/"plan.json",dict(parent=pin(source/"plan.json"),cap=cfg["cap"],
        time=now().isoformat(),failure=pin(original),code=sha(HERE/"rp_finish.py")))
    lab=ReplayLab(VERSION,h/"runtime")
    initial=lab.cpu()
    start=perf_counter()
    try:
        refs=[]
        store=Guided(seed,"G",VERSION,cfg["family"])
        for panel in ("guide","bridge"):
            for path in sorted((JOB/"seek"/panel/"G"/str(seed)).glob("*.receipt.json")):
                d=read(path)
                i=len(refs)
                choice=store.choose() if i else None
                assert i==d["index"] and d["selected"]==choice
                policy=Descendant(store,choice,i)
                r=read(open_pin(d["file"]))
                if r["verified"]:
                    assert r["status"] in ("Death",REFUSED)
                    store.admit(i,r["world"],policy.cut,None,choice)
                    if r["status"]=="Death":
                        store.remember(r["world"],terminal(r),i)
                else:
                    assert i==140 and r["status"]=="ProjectionRejected"
                    store.tapes.append([])
                refs.append(pin(path))
        elapsed=d["wall"]
        past=d["cpu"]
        spent=past+lab.cpu()-initial
        print("restored",len(refs),spent,flush=True)
        while spent<cfg["cap"] and time.time()<cfg["until"]:
            check()
            i=len(refs)
            choice=store.choose()
            policy=Descendant(store,choice,i)
            try:
                r=protected_play(lab,seed,"G",policy)
            except RuntimeError:
                text=(lab.bridge.work/"stderr").read_text(errors="replace")
                assert lab.bridge.proc.poll() is not None and "projected permanent deck" in text
                assert "Normality" in text and text[-2000:] in rejected["error"]
                assert lab.bridge.requests==rejected["requests"]
                r=dict(seed=seed,status="ProjectionRejected",verified=False,requests=lab.bridge.requests,log=text)
                lab.replace_collector()
            raw=put(h/f"{i:04d}.json.gz",r)
            if r["verified"]:
                d=rp_panel.derive(r,policy,choice,store,i,lab)
            else:
                assert r["status"] in ("NativeCRejected","ProjectionRejected")
                store.tapes.append([])
                d=dict(status=r["status"],prefix=policy.cut)
            node=store.nodes[choice["id"]]
            spent=past+lab.cpu()-initial
            d.update(seed=seed,arm="G",index=i,file=raw,scale=policy.scale,
                source=choice["source"],selected=choice,origin=choice["origin"],back=[node.act,node.floor,node.kind],
                cpu=spent,wall=elapsed+perf_counter()-start,inside=spent<=cfg["cap"],timestamp=now().isoformat())
            refs.append(put(h/f"{i:04d}.receipt.json",d))
            print(i,r["status"],spent,flush=True)
            if r["status"]=="Victory":
                break
        summary=put(h/"result.json",dict(seed=seed,arm="G",receipts=refs,stats=store.stats(),
            finish="first_win" if store.witness else "budget",wall=elapsed+perf_counter()-start,cpu=past+lab.cpu()-initial))
        print(put(h.parent.parent/"closed.json",dict(plan=plan,results=[summary])))
    finally:
        lab.close()


if __name__=="__main__":
    resume()
