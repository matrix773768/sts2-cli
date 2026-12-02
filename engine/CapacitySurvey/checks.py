"""Cross-build transition parity, pre-draw negative control, and setup substitutions."""
from collections import Counter
import tempfile,shutil,math
from survey import *
from candidates import task,extract,Pool,fingerprint
def verify():
    tests=Counter();by=Counter();temperature=Counter()
    paths=sorted((OUT/"shards").glob("*/*.gz"))
    with workers(exe=FROZEN,scratch=OUT) as w:
        for path in paths:
            block=gz(path)["groups"]
            specs=[g["spec"] for g in block]
            jobs=[dict(s["job"],sample=False,witness=True,effect_events=True) for s in specs]
            for g,j,row in zip(block,jobs,run(w,jobs),strict=True):
                s=g["spec"];a=next(r for r in g["attempts"] if r["arm"]=="A");begin=len(j["script"])
                assert row["valid"] and row["script_hits"]==begin
                bs=row["boundaries"]
                if s["kind"]=="C":
                    idx=[k for k,(i,c) in enumerate(bs) if i==begin-1 and c["draw"]>=0][j["restore_c"]["ordinal"]]
                    end,edge=bs[idx+1];tests["pre_draw_reference"]+=1
                    assert expanded(bs[idx][1]["board"],row["cards"])==g["pool"]["boards"][a["start"]]
                    ar=a["automatic"]
                    assert ar is not None and ar["from_board"]==a["start"]
                    by["automatic_damage_roots"]+=ar["damage"]>0;by["automatic_loss_roots"]+=ar["loss"]>0
                    by["automatic_recovery_roots"]+=ar["recovery"]>0
                    by["automatic_triggers_roots"]+=any(not e.startswith("CardDrawn {") for e in ar["log"])
                    by["draw_rows"]+=sum(e.startswith("CardDrawn {") for e in ar["log"])
                    by["same_step_successor"]+=end<begin
                else:end,edge=bs[0]
                assert g["pool"]["boards"][a["end"]]==expanded(edge["board"],row["cards"])
                assert a["end_flags"]==[edge["draw"],edge["side_fired"]]
                first_step=begin-int(s["kind"]=="C")
                for i,seg in enumerate(a["events"],first_step):
                    k=j["restore_c"]["ordinal"]+1 if i<begin else 0
                    label,hits=row["detail"][i]["events"][k]
                    assert hits==seg["hits"] and label==(edge["draw"] if i==end else -2)
                    tests["frozen_raw_event_segments"]+=1
                    tests["frozen_player_write_rows"]+=sum(h[1]=="rep9d_hp" for h in hits)
                assert a["boundary"]==("C" if edge["draw"]>=0 else "win" if row["status"]=="BattleVictory" else "death")
                ref=row["detail"][begin:end+1]
                assert len(ref)==len(a["path"])
                for st,other in zip(a["path"],ref):
                    assert st["native"]==other["native"] and st["logits"]==other["logits"]
                    tests["reference_decisions"]+=1
                tests["frozen_A_endpoint_parity"]+=1
                for r in g["attempts"]:
                    if r["arm"]=="B":
                        for st in r["path"]:
                            zz=st["logits"];top=max(zz);idx=st["slot"]
                            if len(zz)<=1:continue
                            for t in (1.,1.5,2.):
                                temperature[str(t)]+=math.log(sum(math.exp((z-top)/t) for z in zz))-(zz[idx]-top)/t
                            temperature["n"]+=1
    # Deliberately perturb one public C, preserving its scripted history. The worker must reject before draw.
    root=next(s for s in gz(OUT/"natural.json.gz") if s["kind"]=="C")
    import copy,subprocess,json,os
    job=task(root,"C",0);job=copy.deepcopy(job);job["restore_c"]["state"]["board"]["hp"]+=1
    with tempfile.TemporaryDirectory(dir=OUT) as td:
        folder=Path(td);model=assets.verify(PIN["weights"]).parent
        for fn in ("capacity.bin","capacity.json"):shutil.copyfile(model/fn,folder/fn)
        shutil.copyfile(assets.verify(HEAD),folder/"demand.json")
        (folder/"jobs.json").write_text(json.dumps([job]))
        proc=subprocess.run([EXE,"worker",REPO/"experiments",folder],input="run\n",text=True,capture_output=True,timeout=30)
        assert proc.returncode and "C replay mismatch before draw" in proc.stderr,proc.stderr[:500]
    save(RESULT/"boundary-acceptance.json",dict(parity=tests,automatic=by,invalid_anchor_rejected=True,temperature_nll={k:v/temperature["n"] for k,v in temperature.items() if k!="n"},sampled_multimenu_steps=temperature["n"]))
def intervene():
    rr=gz(OUT/"per-root.json.gz");specs={s["world"]:s for key in ("natural","historical") for s in gz(OUT/(key+".json.gz"))}
    selected=[]
    for tag in "BC":
        opts=[(r,r["ablations"][tag]) for r in rr if tag in r["ablations"]]
        opts.sort(key=lambda pair:stable("setup test",tag,pair[0]["world"]))
        for r,v in opts[:256]:
            s=specs[r["world"]];j=task(s,tag,v["rep"]);j["force"]=[None]*(len(j["script"])+v["step"])+[v["native"]]
            selected.append((s,j,tag,v))
    result=[]
    store=OUT/"substitutions";store.mkdir(exist_ok=True)
    with workers(exe=EXE,scratch=OUT) as w:
        for d in w.dirs:shutil.copyfile(assets.verify(HEAD),d/"demand.json")
        for off in range(0,len(selected),24):
            part=selected[off:off+24]
            witnesses=[]
            for (s,j,tag,v),row in zip(part,run(w,[j for _,j,_,_ in part]),strict=True):
                pool=Pool()
                alt=extract(row,s,j,tag,v["rep"],pool);st=alt["path"][v["step"]]
                assert st["key"]==v["key"] and st["native"]==v["native"]
                hor,a,l=v["cell"];z=alt["effects"]
                witnesses.append(dict(world=s["world"],part=s["part"],anchor=s["anchor"],forced=j["force"],
                    test=v,attempt=alt,pool=vars(pool)))
                result.append(dict(world=s["world"],arm=tag,source=s["source"],part=s["part"],test=v,
                    alternate=[alt["boundary"],z["damage"],z["player_hit_loss"]],
                    retained=alt["alive"] and alt["boundary"]==hor and z["damage"]>=a and z["player_hit_loss"]<=l))
            zipout(store/("%04d.json.gz"%(off//24)),witnesses)
    zipout(OUT/"substitution-results.json.gz",result)
if __name__=="__main__":(verify if sys.argv[1]=="verify" else intervene)()
