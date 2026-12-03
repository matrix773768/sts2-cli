"""Read the permanent deck at each observed development Boss1 entrance without playing a combat action."""
from observer import BUILD
from collect import *

def features(cards):
    return dict(attack=sum(c["card_type"]=="Attack" for c in cards),
        block_text=sum(c["block"]>0 for c in cards),power=sum(c["card_type"]=="Power" for c in cards),
        cost2plus=sum(c["base_cost"]>=2 for c in cards),cost0=sum(c["base_cost"]==0 for c in cards),
        curse_status=sum(c["card_type"] in ("Curse","Status") for c in cards),
        damage_text=sum(c["damage"]>0 for c in cards),upgraded=sum(c["level"]>0 for c in cards))

def main():
    summary={}
    for tag in DEV:
        sources=[]
        for path in sorted((LOG/"development"/tag).glob("*.gz")):
            for r in zipped(path):
                entry=next((e for e in r["entries"] if e["boss"]==1),None)
                if entry:
                    pos=entry["pos"]
                    sources.append((r["seed"],r["tape"][:pos-1],r["tape"][pos-1],entry,1 in r["pass"]))
        jobs=[full(s,fixture_walk=prefix,one_step=True) for s,prefix,_,_,_ in sources]
        with worker(tag) as w:menus=runs(w,[dict(j,witness=True) for j in jobs])
        locked=[dict(j,terminal_public=True,script=[[m["detail"][0]["key"],a]]) for j,m,(_,_,a,_,_) in zip(jobs,menus,sources)]
        with worker(tag,BUILD/"target/release/rep10a1_terminal.exe") as w:arrivals=runs(w,locked)
        base={r["seed"]:r for r in zipped(LOG/"development-processed"/(tag+".json.gz"))}
        result=[]
        for (seed,_,_,entry,won),r in zip(sources,arrivals):
            s=r["terminal_public"];ref=base[seed]["boss1_entry"]
            assert r["script_hits"]==1 and s["phase"]=="Combat" and s["floor"]==entry["floor"]
            assert [[c["kind"],c["level"]] for c in s["deck"]]==ref["deck"]
            result.append(dict(seed=seed,enc=entry["enc"],won=won,hp=ref["hp"],features=features(s["deck"]),cards=s["deck"]))
        save(LOG/"development-boss-builds"/f"{tag}.json.gz",result)
        groups={}
        for enc in ["all",*sorted({v["enc"] for v in result})]:
            for won in (True,False):
                g=[x for x in result if x["won"]==won and (enc=="all" or x["enc"]==enc)]
                if not g:continue
                groups[enc+("/won" if won else "/failed")]=dict(n=len(g),
                    **{k:sum(x["features"][k] for x in g)/len(g) for k in g[0]["features"]})
        summary[tag]=groups
    pretty(OUT/"boss1-build-profiles.json",summary)

if __name__=="__main__":main()
