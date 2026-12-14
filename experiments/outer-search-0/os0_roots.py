"""Reconstruct ordinary final fires without using future outcomes."""
from collections import Counter
from contextlib import contextmanager
import gzip
import orjson
from os0_env import *
from tp8_validate import p, rank_native
from native22 import Proof, Native
from paths22 import configure

INV = rank_native.INVENTORY
TAGS = {"q":"native1q", "s":"native1s"}
PUBLIC = ("deck","relics","potions","belt","hp","max","gold","act","floor","monster_visits","elite_visits")
ACTIONS = ["RestOption { idx: 0 }", "RestOption { idx: 1 }"]


def binary(kind):
    return open_pin(read(ROOT/TAGS[kind]/"artifact.json")["binary"])


def order(*parts):
    return sha256(orjson.dumps(["OS0.v1",*parts])).hexdigest()


def primary(r):
    return r["public"]["act"]==2 and r["public"]["floor"]==30 and r["decision"]["kind"]=="rest"


def extract(w):
    matches=[m for m in w["menus"] if primary(m)]
    if len(matches)!=1:
        return None
    m=matches[0]
    step=m["step"]
    assert w["full"] and w["tape"][step]==m["decision"]["base"]
    return dict(seed=w["seed"],request=m,tape=w["tape"][:step])


def inventory():
    plan=read(LEGACY/"plan.json")
    assert plan["spec"]["mode"]=="legacy" and len(set(plan["seeds"]))==2048
    records=[]
    for i,seed in enumerate(sorted(plan["seeds"],key=lambda s:order("roster",s))):
        if i%100==0:
            assert not (ROOT/"stop.json").exists()
        receipt=read(LEGACY/f"{seed}.receipt.json")
        assert receipt["full"]==1 and receipt["spec"]==plan["spec"] and receipt["seed"]==seed
        src=receipt["file"]
        packet=orjson.loads(gzip.decompress(open_pin(src).read_bytes()))
        w,=packet["worlds"]
        assert w["seed"]==seed
        r=extract(w)
        if r:
            records.append(dict(r,source=src))
    fixed(ROOT/"inventory.json.gz",dict(inspected=len(plan["seeds"]),records=records,plan=pin(LEGACY/"plan.json")))
    print(len(records),"menu prefixes")


@contextmanager
def tools(with_actor=True):
    configure(Path(os.environ["OS0_TASK"])/"runtime")
    verifier=Proof(binary("s") if with_actor else open_pin(read(TP8/MODELS["s"]/"artifact.json")["binary"]),False)
    actor=Native(binary("q"),True) if with_actor else None
    try:
        yield verifier,actor
    finally:
        verifier.close()
        if actor:
            actor.close()


def inspect(s,seed,*tapes):
    return [item["outer_inspect"] for item in s.check([p.full(seed,outer_inspect=t) for t in tapes])]


def pick(q,seed,tape):
    job=p.full(seed,task="A",local=True,os0_smith=tape)
    result,_,_=q.run(job,None,None,Counter())
    return result


class Unsupported(Exception):
    pass


def require(condition,why):
    if not condition:
        raise Unsupported(why)


def legal(view):
    return {i:v for i,v in enumerate(view["legal"]) if i!=view["mask"]}


def equal(a,b,keys=INV):
    for k in keys:
        assert a[k]==b[k],k


def complete(s,seed,start,slots):
    tapes=[start+[slot] for slot in slots]
    states=inspect(s,seed,*tapes)
    for i,state in enumerate(states):
        require("source" in state,"missing_projection")
        actions=legal(state["public"])
        if "ConfirmDeckSelection" in actions.values():
            require(not any(v.startswith("SmithCard") for v in actions.values()),"compound_smith")
            key=next(k for k,v in actions.items() if v=="ConfirmDeckSelection")
            tapes[i].append(key)
            states[i],=inspect(s,seed,tapes[i])
    return list(zip(tapes,states))


def branch(tape,state,before,boss,upgrade):
    require("source" in state,"no_post")
    a=state["source"]
    require(state["public"]["run"]["phase"]=="MapChoice","intermediate_choice")
    opts=legal(state["public"])
    moves=[i for i,v in opts.items() if v.startswith("Move {")]
    require(len(moves)==1 and all(i in moves or v.startswith("DiscardPotion") for i,v in opts.items()),"non_direct")
    assert a["boss"]==boss and state["pool"]["boss"]==boss
    require(all(a[k]==before[k] for k in INV if k not in ("deck","hp")),"camp_resource_trigger")
    diff=[i for i,(c,d) in enumerate(zip(before["deck"],a["deck"],strict=True)) if c!=d]
    data=None
    if upgrade:
        require(len(diff)==1 and before["hp"]==a["hp"],"multi_or_hp_upgrade")
        i=diff[0]
        c,d=before["deck"][i],a["deck"][i]
        assert c["kind"]==d["kind"] and d["level"]==c["level"]+1
        data=dict(index=i,uid=a["instances"][i],card=d["kind"],before=c,after=d)
    else:
        require(not diff and before["hp"]<=a["hp"]<=a["max"],"complex_rest")
    return dict(tape=tape,move=moves[0],state=a,upgrade=data)


def recover(s,q,r,all_cards=False):
    m=r["request"]
    seed,tape=r["seed"],r["tape"]
    require(m["legal"]==ACTIONS and m["mask"] is None,"nonstandard_menu")
    dec=m["decision"]
    require([c["id"] for c in dec["candidates"]]==[0,1] and all(c["projection"] is not None for c in dec["candidates"]),"missing_projection")
    locations=[n for n in m["nodes"] if n[0]==m["public"]["pos"]]
    require(len(locations)==1,"ambiguous_map")
    node,=locations
    require(node[1]=="RestSite" and len(node[2])==1 and m["nodes"][node[2][0]][1]=="Boss","non_direct_map")
    pre,opened=inspect(s,seed,tape,tape+[1])
    source=pre["source"]
    assert pre["public"]["legal"]==ACTIONS and pre["public"]["mask"] is None
    require(pre["public"]["run"]["rest_options"]==["Rest","Smith { enabled: true }"],"special_options")
    equal(m["public"],source,PUBLIC)
    boss=source["boss"]
    assert source["region"]=="HIVE" and boss and pre["pool"]["boss"]==boss
    require("source" in opened,"missing_smith")
    require(all(opened["source"][k]==source[k] for k in INV),"smith_trigger")
    opts=legal(opened["public"])
    options=[k for k,v in opts.items() if v.startswith(("SmithCard {","UpgradeDeckCard {"))]
    require(bool(options) and all(i in options or v=="ConfirmDeckSelection" for i,v in opts.items()),"complex_upgrade")
    rep=pick(q,seed,tape+[1])
    equal(rep["source"],source)
    selected=rep["os0_action"]
    require(selected in options,"official_nonupgrade")
    assert rep["legal"]==opts[selected]
    slots=[selected]+([i for i in options if i!=selected] if all_cards else [])
    rest,=complete(s,seed,tape,[0])
    states=complete(s,seed,tape+[1],slots)
    choices=[branch(*rest,source,boss,False)]+[branch(*x,source,boss,True) for x in states]
    for i,src in enumerate([choices[0]["state"],opened["source"]]):
        projection=dec["candidates"][i]["projection"]
        equal(src,projection,projection)
    # CardUid(u32::MAX) is shared by many unassigned cards. SmithCard indexes
    # the ordered upgradable subset. Bind to the single changed permanent slot.
    indexes={slot:row["upgrade"]["index"] for slot,row in zip(slots,choices[1:],strict=True)}
    assert len(set(indexes.values()))==len(slots)
    assert [indexes[k] for k in sorted(indexes)]==sorted(indexes.values())
    return dict(seed=seed,source=r.get("source"),boss=boss,pre=source,options={str(k):v for k,v in opts.items()},smith=selected,
        count=len(options),base=dec["base"],choices=choices,root=order("public",m["public"],boss,m["nodes"]))


def scan():
    records=read(ROOT/"inventory.json.gz")["records"]
    with tools(False) as (s,_):
        r=records[0]
        a,b=inspect(s,r["seed"],r["tape"],r["tape"]+[1])
        print(a["public"]["run"].keys(),a["public"]["run"].get("rest_options"))
        print(r["request"]["public"]["pos"],[n for n in r["request"]["nodes"] if n[0]==r["request"]["public"]["pos"]])
        print(str(b["public"]["legal"])[:170],b["public"]["mask"])
        print(p.full(r["seed"]).keys())


def qualify():
    records=read(ROOT/"inventory.json.gz")["records"]
    accepted=[]
    failures=[]
    with tools() as (s,q):
        for r in records:
            assert not (ROOT/"stop.json").exists()
            try:
                cached=ROOT/"roots"/f'{r["seed"]}.json.gz'
                if cached.exists():
                    a=read(cached)
                else:
                    a=recover(s,q,r)
            except Unsupported as e:
                failures.append([r["seed"],str(e)])
                continue
            # Only check the original action continuation after eligibility is fixed.
            w,=orjson.loads(gzip.decompress(open_pin(a["source"]).read_bytes()))["worlds"]
            c=a["choices"][a["base"]]
            t=c["tape"]+[c["move"]]
            assert w["tape"][:len(t)]==t, (r["seed"],a["smith"],t[-3:],w["tape"][len(t)-3:len(t)])
            if not cached.exists():
                save(cached,a)
            accepted.append(a)
    print(len(accepted), Counter((a["boss"],a["base"]) for a in accepted), Counter(x[1] for x in failures))
    fixed(ROOT/"qualified.json.gz",dict(roots=accepted,excluded=failures))


if __name__=="__main__":
    for action in sys.argv[1:]:
        {"inventory":inventory,"scan":scan,"qualify":qualify}[action]()
