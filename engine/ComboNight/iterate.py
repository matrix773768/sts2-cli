"""Choose the next research step from genuine development outcomes and quiet-mode measured throughput."""
from selection import *
import statistics
import ctypes
from ctypes import wintypes

def clock_reserve():
    # Use per-block clocks, avoiding Python/libraries startup on a tiny calibration run.
    calibration={}
    for key in ("A","B","M"):
        rows=[load(p) for p in sorted((LOG/"calibration-runs"/key).glob("*.receipt.json"))]
        assert len(rows)==4
        calibration[key]=sum(r["seconds"] for r in rows)/sum(len(r["rows"]) for r in rows)
    through=sorted((DATA/"g1-index/train").glob("*.json"))[-64:]
    producer=statistics.median(load(p)["seconds"]/load(p)["counts"]["worlds"] for p in through)
    # Calibration ran on one lane alongside other jobs. Two quiet lanes share the same OS budget.
    # Native battle costs come from the cached development panel and its restart ledger.
    bat=load(LOG/"cache-dev/K/clock.json")
    remaining=max(1,bat["fights"]-4*bat.get("preexisting_chunks",0))
    single=1.15*bat["seconds"]/remaining*512*(1914/256)*2.5
    actor_cost=load(LOG/"factorial/F11/clock.json")
    if actor_cost.get("job_cpu_s") and not actor_cost.get("preexisting_chunks"):
        # Four arms, independent forced-tape verification and analysis. Quiet solo throughput is conservatively 1.05.
        single=512*(1914/256)*actor_cost["job_cpu_s"]/actor_cost["fights"]*3.65/1.05+240
    cpu={}
    for key in ("A","B","M"):
        samples=[load(p) for p in (LOG/"calibration-cpu"/key).glob("*.receipt.json")]
        if len(samples)>=4 and all(s.get("lanes")==1 for s in samples):
            cpu[key]=sum(s["job_cpu_s"] for s in samples)/sum(len(s["rows"]) for s in samples)
    whole=4096*(calibration["A"]+calibration["B"]+max(calibration["M"],producer))/2
    if len(cpu)==3:
        # 8% of 16 logical processors = 1.28 CPU seconds/s. Allow substantial efficiency and challenger overhead.
        whole=4096*(cpu["A"]+cpu["B"]+1.2*cpu["M"])/1.05+240
    return dict(calibration_seconds_per_world=calibration,producer_lane_seconds_per_world=producer,
        cpu_seconds_per_world=cpu,single_est_seconds=single,whole_est_seconds=whole,reserve_seconds=max(2700,whole+single+900))

def choose():
    z=load(OUT/"modules-metrics.json")
    keys=["F10","F01","F11","K","K1"]
    choice=development("modules",keys,"M");k=choice["key"]
    base="K" if k=="K1" else "M"
    change=z["pairs"].get(k+"-"+base,{}).get("all",{})
    learned=k in ("F10","F01","F11","K1") and (k!="K1" or load(OUT/"generation-one-choice.json")["key"]!="M")
    clear=bool(learned and change and change["hp"]["ci95"][0]>0 and change["win"]["mean"]>=-.005)
    budget=clock_reserve()
    remaining=END-time.time();free=remaining-budget["reserve_seconds"]
    # Include collector gate, dev labels, both fits, branch-ranking and restored comparison.
    g2_seconds=budget["producer_lane_seconds_per_world"]*(1024+128)/2+5400
    mode="second-generation" if clear and free>g2_seconds else "retain-first"
    selected=load(OUT/"g1-initial-value-selection.json")["selected"]
    family=selected.rsplit("-",1)[0]
    track=load(OUT/(family+"-curve.json"));rms=[r["dev"]["rmse"] for r in track["rows"]]
    improving=statistics.mean(rms[-4:])<=.99*statistics.mean(rms[:4])
    # Repeat the measured fit, pessimistically include the full load, one development arm and ranking.
    panel=load(LOG/"factorial/F11/clock.json")
    extension_seconds=1.30*(track["train_seconds"]+track["load_seconds"]+panel["seconds"])+480
    if not clear and improving and free>extension_seconds:mode="continue-fixed-data"
    obj=dict(epoch=time.time(),selected=k,clear_learning_gain=clear,module_base=base,change=change,
        measured_budget=budget,remaining_seconds=remaining,discretionary_seconds=free,estimated_second_generation_seconds=g2_seconds,
        fixed_data_family=family,fixed_data_improving=improving,estimated_extension_seconds=extension_seconds,
        action=mode,cache_only_k=k=="K",stage_2_work="exact physical prefix caching, full fixed-budget cost/ability comparison and native honesty checks")
    path=OUT/"iteration-decision.json"
    if path.exists():return load(path)
    dump(path,obj);return obj

def step(name,*args):
    record=LOG/"iteration-steps"/(name+".json")
    if record.exists() and load(record)["exit"]==0:return
    decision=load(OUT/"iteration-decision.json")
    cutoff=min(GATE,END-decision["measured_budget"]["reserve_seconds"])
    if time.time()>=cutoff:raise TimeoutError("optional iteration reached the confirmation reserve")
    t=time.time();argv=list(map(str,args));print(name,"started",flush=True)
    sys.path.insert(0,str(REPO/"tools"))
    from training_manager import windows as win
    with win.process_tree() as job:
        proc=subprocess.Popen(argv,cwd=WORK,creationflags=subprocess.CREATE_NO_WINDOW|4)
        try:
            win.attach(job,proc.pid)
            win.checked(ctypes.windll.ntdll.NtResumeProcess(wintypes.HANDLE(int(proc._handle)))==0)
            proc.wait(timeout=max(.1,cutoff-time.time()))
        except subprocess.TimeoutExpired:
            win.drain(job);proc.wait(timeout=8)
            dump(record,dict(start=t,end=time.time(),exit=proc.returncode,argv=argv,reason="confirmation reserve"))
            raise TimeoutError("confirmation reserve")
        finally:
            if proc.poll() is None:proc.kill()
            win.drain(job)
    dump(record,dict(start=t,end=time.time(),exit=proc.returncode,argv=argv))
    if proc.returncode:raise subprocess.CalledProcessError(proc.returncode,argv)

def generation_two(key):
    py=sys.executable;gpu=str(WORK/"rep3e-build/venv/Scripts/python.exe")
    script=lambda s:str(HERE/(s+".py"))
    incumbent=load(OUT/"policies"/(key+".json"))
    actor=Path(incumbent["actor"]["path"]).stem
    critic="old" if incumbent["value"]["sha256"]==load(OUT/"protocol.json")["frozen"]["old_value"]["sha256"] else Path(incumbent["value"]["path"]).stem
    cached="cached-v1" in incumbent["binary"]["path"];tag="cached-v1" if cached else "collect-v2"
    make("G2P","combo",actor,critic,tag=tag,explore=incumbent["explore"])
    step("gate",py,script("study"),"panel","generation-two-gate","gate",64,"G2P")
    step("replay",py,script("study"),"audit","generation-two-gate","gate",64,"G2P")
    step("privacy",py,script("privacy"),"G2P")
    g2producer("G2P")
    step("dev",py,script("production"),"batch","g2","dev",0,128,2)
    step("train",py,script("production"),"batch","g2","train",0,1024,2)
    step("rank",py,script("rank_panel"),"g2",192)
    step("v2",py,script("milestone"),"g2",4096,"v2-main",gpu,script("fit_value"),"v2-main","g2",4096,4096,"new",
         "../rep12a-v1/n262144" if critic=="old" else critic)
    step("actor2",gpu,script("train_actor"),"actor2","g2-actor",256,3072,actor.removesuffix("-best"))
    names=list(dict.fromkeys(["old",critic,"v2-main-best","v2-main-2048"]))
    step("values",py,script("value_eval"),"g2","second",",".join(names))
    picked=load(OUT/"g2-second-value-selection.json")["selected"] or "v2-main-best"
    make("G2","combo","actor2-best",picked,tag=tag)
    step("deploy-dev",py,script("study"),"panel","gen-two-dev","dev",256,"G2")
    folder={"M":"costs","K":"cache-dev","K1":"learned-cache"}.get(key,"factorial")
    step("compare",py,script("metrics"),"generation-two",key+"@"+folder+",G2@gen-two-dev")
    z=load(OUT/"generation-two-metrics.json");r=z["pairs"]["G2-"+key]["all"]
    use=r["hp"]["mean"]>0 and r["win"]["ci95"][1]>=-.01
    dump(OUT/"generation-two-choice.json",dict(key="G2" if use else key,vs_parent=r,actor="actor2-best",value=picked))
    return "G2" if use else key

def fixed_data(key,family):
    py=sys.executable;gpu=WORK/"rep3e-build/venv/Scripts/python.exe"
    incumbent=load(OUT/"policies"/(key+".json"))
    parent=load(OUT/"g1-initial-value-selection.json")["selected"]
    step("fixed-data-fit",gpu,HERE/"continued_fit.py",family)
    step("fixed-data-values",py,HERE/"value_eval.py","g1","extended",",".join(["old",parent,"v1-extended-best","v1-extended-8192"]))
    picked=load(OUT/"g1-extended-value-selection.json")["selected"]
    answer=dict(original=key,selected_before=parent,value=picked,family=family,from_step=4096,to_step=8192)
    if picked!=parent:
        tag="cached-v1" if "cached-v1" in incumbent["binary"]["path"] else "combo-v1"
        make("Fplus","combo",Path(incumbent["actor"]["path"]).stem,picked,level=incumbent["level"],tag=tag,explore=incumbent["explore"])
        step("fixed-data-dev",py,HERE/"study.py","panel","fixed-data-dev","dev",256,"Fplus")
        folder={"M":"costs","K":"cache-dev","K1":"learned-cache"}.get(key,"factorial")
        step("fixed-data-compare",py,HERE/"metrics.py","fixed-data",key+"@"+folder+",Fplus@fixed-data-dev")
        change=load(OUT/"fixed-data-metrics.json")["pairs"]["Fplus-"+key]["all"];answer["vs_parent"]=change
        if change["hp"]["mean"]>0 and change["win"]["ci95"][1]>=-.01:key="Fplus"
    dump(OUT/"fixed-data-choice.json",dict(answer,selected_after=key))
    return key

def run():
    d=choose();key=d["selected"]
    try:
        if d["action"]=="second-generation":key=generation_two(key)
        elif d["action"]=="continue-fixed-data":key=fixed_data(key,d["fixed_data_family"])
    except (subprocess.CalledProcessError,OSError,AssertionError) as exc:
        # An optional fit or second-generation native gate cannot invalidate the accepted first generation.
        dump(LOG/"witness-optional-iteration.json",dict(action=d["action"],error=repr(exc),retained=key,epoch=time.time()))
        print("retaining accepted development selection",key,repr(exc),flush=True)
    seal(key)
    print("sealed",key,flush=True)

if __name__=="__main__":run()
