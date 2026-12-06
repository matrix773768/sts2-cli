"""Native O96 screens and complete development reviews using LOOP-1 rules."""
from concurrent.futures import ProcessPoolExecutor
from time import sleep,time

from dose_paths import DOSES,LOOP1,OUT,RAW,cutoff,read,save,sha
from loop1_eval import eligible,evaluate,improve,panel_plan,safety
import loop1_eval
import loop1_play


def boot():
    loop1_play.RAW=RAW
    loop1_play.start()


def fits():
    return sorted(OUT.glob("fit-E*-??.json"),key=lambda p:(p.stem[-2:],p.stem))


def screens():
    out={a:[] for a in DOSES}
    for f in sorted(OUT.glob("screen-E*-??.json")):
        r=read(f)
        out[r["arm"]].append(r)
    return out


def review(work,panels):
    base=read(OUT/"input-contract.json")["base"]
    chosen={}
    available=screens()
    for arm,hist in available.items():
        if not hist:continue
        good=[p for p in hist if eligible(p["result"]) and improve(p["result"])>0]
        best=max(good,key=lambda r:(improve(r["result"]),-r["gen"]),default=None)
        def point(x):
            return dict(arm=x["arm"],gen=x["gen"],weight=x["weight"],roll=96)
        chosen[arm]=dict(latest=point(hist[-1]),best=point(best) if best else dict(arm="J-B",gen=0,weight=base,roll=96))
    common=min(map(len,available.values()))
    if common and any(len(hist)!=common for hist in available.values()):
        for arm,hist in available.items():chosen[arm]["common"]=point(hist[common-1])
    save(OUT/"final-selection.json",dict(points=chosen,rule="Original LOOP-1 screen eligibility; positive Hard point or frozen base",
                              common=common))
    final={}
    cached={}
    for mode in ("latest","best","common"):
        for arm,modes in chosen.items():
            q=modes.get(mode)
            if not q:continue
            if q["arm"]=="J-B":
                final.setdefault(arm,{})[mode]=dict(point=q,archived_frozen_baseline=True)
            else:
                token=q["weight"]["sha256"]
                if token not in cached:
                    if time()+28>=cutoff("evaluation"):continue
                    cached[token]=evaluate(work,q,panels,None,"final",cutoff("evaluation"))
                final.setdefault(arm,{})[mode]=dict(point=q,result=cached[token])
            save(OUT/"battle-final.json",dict(choices=chosen,results=final))
    e4=read(LOOP1/"generation-progress.json")["points"]["FIX"]
    full=read(LOOP1/"final.json")["results"]["FIX"]
    save(OUT/"E4-archived.json",dict(dose=4,source=sha(LOOP1/"generation-progress.json"),
        complete=full,screens=[dict(gen=r["gen"],result=r["evaluation"],weight=r["training"]["learning"]["weight"]) for r in e4]))
    print("full reviews", {k:list(v) for k,v in final.items()},flush=True)


def main():
    loop1_eval.OUT=OUT
    panels,subset=panel_plan()
    assert read(OUT/"evaluation-plan.json")==read(LOOP1/"evaluation-plan.json")
    with ProcessPoolExecutor(10,initializer=boot) as work:
        done=set()
        while time()+35<cutoff("evaluation"):
            todo=[f for f in fits() if f.name not in done]
            for path in todo:
                q=read(path)
                arm,gen=q["arm"],q["gen"]
                out=OUT/f"screen-{arm}-{gen:02}.json"
                if not out.exists():
                    policy=dict(arm=arm,gen=gen,weight=q["ref"],roll=96)
                    result=evaluate(work,policy,panels,subset,"screen-raw",cutoff("evaluation"))
                    flag=safety(result)
                    save(out,dict(arm=arm,gen=gen,weight=q["ref"],result=result,stop=flag))
                    print("dose screen",arm,gen,improve(result) if not flag else flag,flush=True)
                done.add(path.name)
            if (OUT/"fit-complete.json").exists() and set(p.name for p in fits())<=done:
                break
            sleep(2)
        if (OUT/"input-contract.json").exists():
            review(work,panels)


if __name__=="__main__":
    main()
