"""Diagnostic forced histories use independently replayed real endpoints; the probe is a sidecar."""
from panels import *

def incoming(b):
    return sum(e["attack"][0]*e["attack"][1] for e in b["enemies"] if e["hp"]>0 and e["attack"])

def details(board,deck,packet,sc,alpha):
    judge=Judge(sc,alpha,True);judge(dict(c_menu=[dict(end=board)],deck=deck,approx_packets=[packet]))
    r=judge.rows[0];raw=r["raw"][0];probe=r["probe"][0];d=r["details"][0];groups=[]
    if d:
        for g,val in zip(packet["groups"],d["values"]):
            miss=0 if g["known"] else absent(*packet["bag"],g["middle"])*absent(*packet["shuffle"],g["discard"])
            outcomes=[]
            for t,how,delta in g["outcomes"]:
                v=raw if delta is None else (float(delta["hp"]) if delta.get("terminal") else sc.values([board|delta],deck)[0])
                after=None
                if delta is not None:
                    if delta.get("terminal") and delta["hp"]>0:after=[0]*len(board["enemies"])
                    elif not delta.get("terminal"):
                        after=[e["hp"] for e in delta.get("enemies",board["enemies"])]
                outcomes.append(dict(target=t,method=how,value=v,after_enemy_hp=after,approx_ending_hp=(delta.get("hp",board["hp"]) if delta is not None else None)))
            groups.append(dict(card=g["card"],p=1-miss,known=g["known"],value=val,targets=outcomes))
    released=None
    if d and len(board["top"])==1 and packet["top"]==1 and not packet["shuffle"][1]:
        # Mechanism diagnostic: remove certainty only; hold the same conditional card values fixed.
        card=board["top"][0];matches=[i for i,g in enumerate(packet["groups"]) if (g["card"],g["level"])==(card["kind"],card["level"])]
        if len(matches)==1 and all(c["kind"]!=card["kind"] for c in board["hand"]+board["bottom"]):
            idx=matches[0];hyp=dict(packet,groups=[dict(g) for g in packet["groups"]])
            n,t=packet["bag"];hyp["bag"]=[n+1,min(n+1,t+1)]
            hyp["groups"][idx].update(known=False,middle=hyp["groups"][idx]["middle"]+1)
            released=best_expectation(hyp,raw,d["pass_value"],d["values"])
    return dict(raw=raw,probe=probe,released_top_probe=released,corrected=(1-alpha)*raw+alpha*probe,hp=board["hp"],incoming=incoming(board),top=[c["kind"] for c in board["top"]],
                retained=[c["kind"] for c in board["hand"]],powers=board["powers"],enemy_hp=[e["hp"] for e in board["enemies"]],enemy_powers=[e["powers"] for e in board["enemies"]],
                pass_value=d["pass_value"] if d else None,groups=groups,missing=packet.get("missing"))

def history(alpha,sc):
    ms=load(ASSET/"experiment-logs/rep12a-v1/case-menus.json.gz")
    j=next(r for r in read(REPO/"experiments/m1-rep-10a1/fight-entries.json") if r["floor"]==7)
    base=full(j["seed"],task="C",pct=0,act=1,floor=7,room=j["room"],enc=j["enc"],boss=0,open=True,measure_prefix=True)
    rows=[];sidecars=[]
    for k in range(0,len(ms),8):
        chunk=ms[k:k+8]
        js=[dict(base,prefix=m["prefix"],force=m["physical"],history_probe=True) for m in chunk]
        for m,w in zip(chunk,sim(js,EXE)):
            f,=w["settled"];s,b=f["cs"][0];assert s==len(m["physical"])-1 and b==m["board"] and f["hp"]==m["terminal_hp"]
            row=details(b,m["deck"],w["history_probes"][0],sc,alpha)
            rows.append(dict(turn=m["turn"],plan=m["plan"],actual=f["hp"],**row))
            sidecars.append(dict(approximate_scoring_only=True,turn=m["turn"],plan=m["plan"],input=b,deck=m["deck"],packet=w["history_probes"][0]))
    for row in rows:
        for key in ("raw","corrected"):
            row[key+"_rank"]=1+sum(r[key]>row[key] for r in rows if r["turn"]==row["turn"])
    write(OUT/"historical-case.json",dict(seed=j["seed"],encounter=j["enc"],alpha=alpha,rows=rows,role="diagnostic only; true continuations U5313"))
    dump(LOG/"historical-probe-sidecars.json.gz",sidecars)
def natural(alpha,sc):
    # Select by predeclared public board attributes, not by value or realized outcome.
    chosen={};seen=Counter()
    def historic_dev():
        folder=ASSET/"trajectories/rep12b-night-v1/greedy/dev"
        for path in sorted(folder.glob("*.gz")):
            for w in load(path):
                for f in w["settled"]:
                    j=full(w["world"],task="C",prefix=w["tape"][:f["entry_step"]],floor=f["floor"],act=1,enc=f["enc"],room=f["room"],boss=f["boss"],pct=0,measure_prefix=True)
                    yield j,dict(f,deck_def=[w["cards"][i] for i in f["deck"]])
    for j,f in itertools.chain(roots("dev",48),historic_dev()):
        for step,b in f["cs"]:
            attack=incoming(b);keys=[]
            if b["top"]:keys.append("known_top")
            if b["top"] and attack>=12:keys.append("top_under_attack")
            if b["hand"]:keys.append("retained")
            if b["powers"]:keys.append("ongoing_power")
            if attack>=12:keys.append("future_defense")
            for key in keys:
                seen[key]+=1
                if key not in chosen:chosen[key]=(j,f,step)
        if all(k in chosen for k in ("known_top","top_under_attack","retained","ongoing_power","future_defense")):break
    data={};sidecars={}
    for key,(j,f,step) in chosen.items():
        seq=[a[1] for a in f["actions"]];job=dict(j,force=seq,open=True,history_probe=True)
        w,=sim([job],EXE);actual,=w["settled"];assert actual["hp"]==f["hp"] and len(actual["cs"])==len(w["history_probes"])
        assert [a[1] for a in actual["actions"]]==seq
        local_step=step-f["entry_step"]
        ix=next(i for i,(s,b) in enumerate(actual["cs"]) if s==local_step);b=actual["cs"][ix][1];p=w["history_probes"][ix]
        data[key]=dict(world=j["seed"],floor=j["floor"],world_step=step,step=local_step,physical=seq[:local_step+1],**details(b,f["deck_def"],p,sc,alpha))
        sidecars[key]=dict(approximate_scoring_only=True,input=b,deck=f["deck_def"],packet=p)
    write(OUT/"natural-cases.json",dict(available=seen,rows=data))
    dump(LOG/"natural-probe-sidecars.json.gz",sidecars)
def forced_ranks(alpha,sc,formal=False):
    stage,arm,split=("formal-battle","B","battle") if formal else ("dev","0.25","dev")
    n=read(OUT/"formal-seal.json")["battle_worlds"] if formal else 48
    sample=[];lookup={(j["seed"],len(j["prefix"])):j for j,_ in roots(split,n)}
    # One priced, deployable menu per source world; max four paths; deterministic sampling.
    used=set()
    for p in sorted((LOG/stage/arm).glob("*.gz")):
        for r in load(p)["rows"]:
            if r["world"] in used:continue
            ms=[m for m in r["menus"] if m["deploy"] and len(m["actions"])>=2 and max(abs(x-y) for x,y in zip(m["raw"],m["probe"]))>.02]
            if not ms:continue
            m=ms[(r["world"]+r["entry_step"])%len(ms)];used.add(r["world"])
            ids=list(range(len(m["actions"])))
            # Spread across emitted candidates in order, irrespective of their scores or results.
            if len(ids)>4:ids=[ids[(len(ids)-1)*i//3] for i in range(4)]
            j=lookup[r["world"],r["entry_step"]]
            jobs=[dict(j,prefix=j["prefix"]+r["actions"][:m["step"]],force=m["actions"][i],open=True) for i in ids]
            ws=sim(jobs,wire.TEACH)
            vs=[]
            for i,w in zip(ids,ws):
                f,=w["settled"];assert [a[1] for a in f["actions"][:len(m["actions"][i])]]==m["actions"][i]
                vs.append(dict(path=m["actions"][i],hp=f["hp"],raw=m["raw"][i],probe=m["probe"][i],corrected=(1-alpha)*m["raw"][i]+alpha*m["probe"][i]))
            sample.append(dict(world=r["world"],floor=j["floor"],step=m["step"],options=vs))
    def stats(key):
        right=total=diff=0;regret=[];bias=[];mae=[];deathproxy=realdeath=0
        for m in sample:
            xs=m["options"];best=max(x["hp"] for x in xs)
            regret.append(best-xs[max(range(len(xs)),key=lambda i:xs[i][key])]["hp"])
            for x in xs:
                delta=x[key]-x["hp"];bias.append(delta);mae.append(abs(delta));deathproxy+=x[key]<=0;realdeath+=x["hp"]==0
            for a,b in itertools.combinations(xs,2):
                delta=a["hp"]-b["hp"];est=a[key]-b[key]
                if delta:
                    total+=1;right+=(est*delta>0)+.5*(est==0);diff+=abs(delta-est)
        return dict(non_tied=total,accuracy=right/total if total else None,gap_mae=diff/total if total else None,regret=sum(regret)/max(1,len(regret)),
            bias=sum(bias)/max(1,len(bias)),mae=sum(mae)/max(1,len(mae)),nonpositive_estimate=deathproxy,true_deaths=realdeath)
    filename="formal-rank-diagnostic.json" if formal else "forced-rank-diagnostic.json"
    write(OUT/filename,dict(menus=len(sample),role=stage+" diagnostic; same deterministic menu sampling rule, each actual forced path continues U5313, no training labels",scores={k:stats(k) for k in ("raw","corrected","probe")},rows=sample))
if __name__=="__main__":
    a=read(OUT/"formal-seal.json")["alpha"];sc=value()
    if sys.argv[1:]==["formal-ranks"]:
        forced_ranks(a,sc,True);sys.exit(0)
    if not (OUT/"historical-case.json").exists():history(a,sc)
    natural(a,sc);forced_ranks(a,sc)

