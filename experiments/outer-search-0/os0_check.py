"""Bounded entry diagnostics. Natural witnesses cannot be sent to the selector."""
from os0_run import *


def pilot():
    xs=read(ROOT/"qualified.json.gz")["roots"]
    # Balanced engineering panel only. Preserve the shuffled order for later panels.
    bosses=sorted({r["boss"] for r in xs})
    assert len(bosses)==3
    selected=[]
    for i in range(16):
        b=bosses[i%3]
        options=[r for r in xs if r["boss"]==b and r not in selected]
        seen={r["choices"][1]["upgrade"]["after"]["card_type"] for r in selected if r["boss"]==b}
        def priority(r):
            t=r["choices"][1]["upgrade"]["after"]["card_type"]
            return (r["base"]!=int(i<3),t in seen,abs(r["pre"]["hp"]/r["pre"]["max"]-((i//3)%4+.5)/4))
        selected.append(min(options,key=priority))
    fixed(ROOT/"pilot.json.gz",selected)
    print(Counter(r["boss"] for r in selected),Counter(r["base"] for r in selected),flush=True)
    return selected


def execute(s,seed,q,tape=None):
    result,=s.check([p.full(seed,task="C",open=True,outer_query=q,paired_audit=tape or [])])
    return result


def delta(a,b):
    return [k for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)]


def checks(s,r):
    pairs=[]
    for i,c in enumerate(r["choices"]):
        actor,q=query(r,i,0,0)
        u=execute(s,actor,q)
        assert "outer_root" in u, str(u)[:400]
        root=u["outer_root"]
        equal(root["pre_move"],c["state"])
        assert root["encounter"]==r["boss"] and root["room"]=="Boss"
        assert root["move"]==c["move"]
        entered=root["entered"]
        assert root["entry_hp"]==entered["hp"] and root["initial"]["board"]["hp"]>0
        if entered["hp"]!=root["initial"]["board"]["hp"]:
            print(r["seed"],i,"run / initialized HP",entered["hp"],root["initial"]["board"]["hp"],entered["relics"])
        assert entered["floor"]==31 and entered["act"]==2
        diff=delta(root["pre_move"],entered)
        standard={k:v for k,v in q.items() if not k.startswith("os0_")}
        old=execute(s,r["seed"],standard)["outer_root"]
        equal(old["source"],c["state"])
        # Same synthetic condition with a distinct job seed cannot change the physical entrance.
        assert execute(s,actor^0x55555555,q)["outer_root"]==root
        alt=execute(s,actor,dict(q,key=schedule(r,0,1)[0]))["outer_root"]
        assert root["pre_move"]==alt["pre_move"]
        pairs.append(dict(entry=root,standard=old,pre_to_boss=diff,
            standard_to_boss=delta(old["entered"],entered),
            board_changes=delta(old["initial"]["board"],root["initial"]["board"]),
            other_key_changes=delta(root["initial"]["board"],alt["initial"]["board"])))
    c=r["choices"][r["base"]]
    w,=orjson.loads(gzip.decompress(open_pin(r["source"]).read_bytes()))["worlds"]
    t=c["tape"]+[c["move"]]
    assert w["tape"][:len(t)]==t
    witness=dict(act2_standard=True,enc=r["boss"],hp="actual",prefix=c["tape"],os0_move=c["move"],os0_witness=True)
    actual=execute(s,r["seed"],witness,w["tape"][len(t):])
    assert actual["status"]=="verified",str(actual)[:300]
    equal(actual["outer_root"]["entered"],w["boss"][-1][2])
    assert actual["win"]==(w["status"]=="Boss2Clear")
    # The original observed outcome is retained in this audit file only.
    return dict(seed=r["seed"],boss=r["boss"],pairs=pairs,witness=actual)


def negatives(s,r):
    actor,q=query(r,0,0,0)
    rejected=[]
    for tweak in [dict(enc="VANTOM_BOSS"),dict(hp="full"),dict(os0_move=49),
                  dict(key=None),dict(os0_witness=True),dict(act2_standard=False),
                  dict(prefix=q["prefix"][:-1]),dict(tp8_resume=[1])]:
        result=execute(s,actor,q|tweak)
        assert result["status"]=="UnsupportedEntry",tweak
        rejected.append([tweak,result["reason"]])
    return rejected


def main():
    rows=pilot()
    observations=[]
    with tools() as (s,q):
        for r in rows:
            data=checks(s,r)
            observations.append(data)
            if len(observations)==1:
                print(data["pairs"][0]["pre_to_boss"],data["pairs"][0]["board_changes"],flush=True)
        rejected=negatives(s,rows[0])
    changes=Counter(tuple(x["pre_to_boss"]) for r in observations for x in r["pairs"])
    print("entry",changes, "negative",len(rejected),flush=True)
    fixed(ROOT/"accept.json.gz",dict(articles=observations,negative=rejected))
    assert set(changes)=={("floor",)},changes
    plan(ROOT/"plans/pilot.json.gz",rows,0,4)


if __name__=="__main__":
    if sys.argv[1:]==["smoke"]:
        first=next(r for r in read(ROOT/"inventory.json.gz")["records"]
                   if (ROOT/"roots"/f'{r["seed"]}.json.gz').exists())
        r=read(ROOT/"roots"/f'{first["seed"]}.json.gz')
        with tools() as (s,q):
            data=checks(s,r)
            print(r["seed"], [(v["pre_to_boss"],v["board_changes"]) for v in data["pairs"]])
            print([reason for _,reason in negatives(s,r)])
    else:
        main()
