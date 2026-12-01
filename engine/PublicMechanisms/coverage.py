"""Paired 128-transition production, with separately timed independent native verification."""
import gzip
import json
import random
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

from probe_build import BUILD, HERE, LOG, OUT, REPO, ROOT, assets
sys.path.insert(0, str(HERE.parent / "TacticalLabels"))
from labels import reduce_tree


def read(path):
    return json.loads(path.read_bytes())


def run(exe, jobs, name, directory):
    inp = directory / (name + "-jobs.json")
    dest = directory / (name + ".jsonl")
    inp.write_text(json.dumps(jobs))
    start = time.perf_counter()
    subprocess.run([exe, inp, dest], check=True)
    wall = time.perf_counter() - start
    with dest.open() as stream:
        return [json.loads(line) for line in stream], wall, dest


def collect(roots, previous=None):
    c = Counter()
    for r in roots:
        rows, ns, edges = reduce_tree(r, 128)
        c.update(roots=1, transitions=r["used"], search_ns=ns, all=len(rows),
                 zero_roots=int(r["used"] == 0), at_budget=int(r["used"] == 128))
        for x in rows:
            i=x["first"]
            levels=x["levels"]
            c["choice"] += x["choice"]
            c["D1"] += bool(levels[1]["values"][0].get("total"))
            c["D1_resolved"] += not x["unresolved_first"]
            for depth in (2,3,5):
                hit=any(s["combo"] for d,s in levels.items() if d>=depth)
                c[f"D{depth}+"]+=hit
                if previous is not None and previous[r["job"]["id"]][i]:
                    c[f"D{depth}+/old_choice"]+=hit
            for d in (1,2,3,5):
                for j,hp in enumerate(r["root"][3]):
                    if hp<=0:continue
                    ev=levels[d]["values"][0].get(f"kill/{j}",["unknown"])[0]
                    c[f"D{d}/kill/{ev}"]+=1
                    if x["choice"]:c[f"D{d}/choice/kill/{ev}"]+=1
            first=next((e for e in edges if e[0]==[i]),None)
            if first and first[6] and x["unresolved_first"]:c["unknown_active"]+=1
    return c


def main():
    directory=LOG / ("coverage-" + str(time.time_ns()))
    directory.mkdir(parents=True)
    frozen_panel=assets.resolve("experiment-logs/rep7a-certified-v2/panel.json")
    panel=read(frozen_panel)
    jobs=[dict(j,budget=128) for j in panel if j["panel"]=="natural"]
    assert len(jobs)==512
    oldexe=ROOT/"rep7a-work/target/release/rep7a.exe"
    newexe=BUILD/"target/release/probe7a1.exe"
    old,tw,raw_old=run(oldexe,jobs,"old",directory)
    new,nw,raw_new=run(newexe,jobs,"new",directory)
    for a,b in zip(old,new):
        for k in ("job","menu","root","prefix","board"):assert a[k]==b[k]
    fixed={r["job"]["id"]:[x["choice"] for x in reduce_tree(r,128)[0]] for r in old}
    donor=json.load(gzip.open(REPO/"experiments/m1-rep-6b/panel.json.gz"))
    ids={j["id"] for j in panel}
    rng=random.Random(70101)
    late=[]
    for act in (2,3):
        pool=[j for j in donor if j["act"]==act and j["id"] not in ids]
        late.extend(dict(j,walk=[],budget=128,split="diagnostic",panel="late") for j in rng.sample(pool,min(20,len(pool))))
    older,_,_=run(oldexe,late,"old-late",directory)
    later,_,raw_late=run(newexe,late,"new-late",directory)
    complex_roots=sorted(range(len(new)),key=lambda i:(len(new[i]["board"]["relics"]),len({c["kind"] for c in new[i]["deck"]})),reverse=True)[:32]
    allroots=new+later
    smoke=[r for r in new if 12<=r["used"]<128 and sum(e[1]=="ok" for e in r["edges"])>=8][:12]
    audit,aw,raw_audit=run(newexe,[dict(r["job"],verify=True,perturb=True,prefix_audit=True) for r in allroots]+[dict(r["job"],reverse=True) for r in smoke],"proof",directory)
    prefixes=[];replays=0
    for a,b in zip(allroots,audit):
        for k in ("edges","root","menu","board","ordinary","prefix"):assert a[k]==b[k]
        assert b["replayed"]==sum(e[2] is not None for e in b["edges"])
        replays+=b["replayed"]
        for i,v in b["before_draw"]:
            prefixes.append(dict(root=a["job"]["id"],panel=a["job"]["panel"],action=a["menu"][i],index=i,root_facts=a["root"][:4],mid=v))
    for a,b in zip(smoke,audit[len(allroots):]):
        def values(r):return {tuple(e[0]):e[1:5]+e[6:] for e in r["edges"]}
        assert values(a)==values(b)
    byact={}
    for act in (2,3):
        byact[act]=[collect([r for r in rs if r["job"]["act"]==act]) for rs in (older,later)]
    old_stats,new_stats=collect(old,fixed),collect(new,fixed)
    assert old_stats["all"]==2817 and old_stats["choice"]==402 and old_stats["unknown_active"]==1641
    result=dict(baseline="39baaa872ea0ab2e09e297d32c10716cbec2aec2",panel=assets.entry(frozen_panel),
         wall_s=[tw,nw],old=old_stats,new=new_stats,exe_hash=[assets.sha(oldexe),assets.sha(newexe)],
         extra_late=byact,complex=[collect([r[i] for i in complex_roots]) for r in (old,new)],
         complex_ids=[new[i]["job"]["id"] for i in complex_roots], min_complex_relics=min(len(new[i]["board"]["relics"]) for i in complex_roots),
         validation=dict(roots=len(allroots),verified_native_prefixes=replays,oracle=len(smoke),wall_s=aw,
                         partial_count=len(prefixes),partial_examples=prefixes[:8]),
         artifacts={k:assets.entry(p) for k,p in dict(old=raw_old,new=raw_new,diag=raw_late,verification=raw_audit).items()})
    (OUT/"coverage.json").write_text(json.dumps(result,indent=2))
    print(old_stats,new_stats)
if __name__=="__main__":main()
