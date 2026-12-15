"""A separate, post-hoc, same-entry diagnostic on the engineering world's last fight only."""
from rp_run import *
from rp_lab import receipt
from rp_readback import decode
import inspect as introspection
import tp8_validate
import tp8_natural_run


class Diagnostic(ReplayLab):
    limit=96
    def begin_exchange(self,job,arm,**kw):
        kw["budget"]=self.limit
        return super().begin_exchange(job,arm,**kw)


def validator():
    # The stock TP8 validator only accepts its original 96/64/32 campaign.
    # Adapt the hard limit solely for this isolated process. All actual steps,
    # choices, short tapes, quotes and admission checks remain unmodified.
    original=introspection.getsource(tp8_validate.validate_policy)
    line='budget={"o64":64,"o32":32}.get(arm,96) if scoped else 96'
    assert original.count(line)==1 and original.count("if budget!=96:")==1
    code=original.replace(line,'assert not scoped and arm=="o96"\n        budget=384')
    code=code.replace("if budget!=96:","if budget!=384:")
    env=dict(vars(tp8_validate))
    exec(compile(code,"rp0_tactical_verify384","exec"),env)
    return env["validate_policy"],sha256(code.encode()).hexdigest()


def run(tag):
    src=JOB/"panels/frontier/E/1692417282"
    out=JOB/"diagnostic"/tag
    # The first and the two highest-entry examples among indices 0..79.
    pool=[]
    for i in range(80):
        ref=read(src/f"{i:04d}.receipt.json")
        if ref["status"]=="Death" and ref["stages"]==[1,2,3]:
            rec=decode(ref["file"])["record"]
            pool.append((rec["world"]["settled"][-1]["entry"],i,ref))
    selected=[pool[0],*sorted(pool[1:],reverse=True)[:2]]
    assert len({i for _,i,_ in selected})==3
    verify384,digest=validator()
    put(out/"plan.json",dict(family="engineering-only",selection=[(hp,i,r["file"]) for hp,i,r in selected],
        limits=[96,384],code=digest))
    lab=Diagnostic("build3",out/"runtime")
    rows=[]
    try:
        for hp,i,ref in selected:
            old=decode(ref["file"])["record"]["world"]
            target=old["settled"][-1]
            assert target["boss"]==4
            prefix=old["tape"][:target["entry_step"]]
            def choose(req):
                assert req["step"]<len(prefix)
                return receipt(req,prefix[req["step"]])
            for n in (96,384):
                lab.limit=n
                tp8_natural_run.validate_policy=tp8_validate.validate_policy if n==96 else verify384
                r=lab.play(ref["seed"],choose,prefix)
                w=r["world"]
                assert r["verified"] and w["ov_fights"]==old["ov_fights"]
                assert w["settled"][:-1]==old["settled"][:-1]
                end=w["settled"][-1]
                assert all(end[k]==target[k] for k in ("before","deck","enc","entry_step","entry","boss"))
                if n==96:
                    assert w["tape"]==old["tape"] and w["settled"]==old["settled"]
                raw=put(out/f"{i}-{n}.json.gz",r)
                rows.append(dict(index=i,limit=n,entry=hp,status=r["status"],exit=end["hp"],
                    searches=r["search"]["transitions"],short=r["proof"]["counts"],moves=len(end["actions"]),
                    cpu=r["cpu_run"]+r["cpu_proof"],payload=raw))
                print(i,hp,n,r["status"],end["hp"],flush=True)
    finally:
        tp8_natural_run.validate_policy=tp8_validate.validate_policy
        lab.close()
    put(out/"outcomes.json",dict(plan=pin(out/"plan.json"),rows=rows))


if __name__=="__main__":
    run(sys.argv[1])
