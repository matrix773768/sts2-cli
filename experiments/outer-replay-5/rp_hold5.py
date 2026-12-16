"""Test A/B/C from an identical legal ancestor. Re-evaluate every constraint on proof boards."""
from domain5 import *
from rp_batch5 import *
from rp_panels5 import PLAN,RES
from rp_history5 import tail
import re

BACKEND="stage5b"
def held(arm,step,action):
    if arm=="A" or not action.startswith(("DrinkPotion","DiscardPotion")) or step["boss"]!=3:
        return False
    if arm=="C":
        return True
    assert arm=="B"
    if 5*step["hp"]<=2*step["max"] or step["hp"]+step["block"]<=step["incoming"]:
        return False
    slots=step["belt"]
    drug=slots[int(re.search(r"potion_slot: (\d+)",action)[1])]
    return drug!="PotionShapedRock" and (drug=="FairyInABottle" or sum(
        s not in ("PotionShapedRock","FairyInABottle") for s in slots)<=1)


class ReserveLab(Lab2):
    arm="A"
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        # bind_end compares all boundary keys against the independent historical
        # extra proof. Keep its exact legacy schema. Trace-only fields are checked
        # separately after the complete stock proof in audit().
        self.menu_proof=self.boundary_proof
        self.boundary_proof=Proof(open_pin(read(JOB/"stage2/backend.json")["proof3"]),False)
        self.boundary_proof.check=self.bound(self.boundary_proof.check)
    def close(self):
        self.menu_proof.close()
        super().close()
    def begin_exchange(self,job,arm,**kw):
        assert self.who==FIX and self.draw and kw.get("budget",96)==96
        return super().begin_exchange(dict(job,rp5_mode="ABC".index(self.arm)),arm,**kw)
    def play(self,*a,**kw):
        r=super().play(*a,**kw)
        r["rp5_arm"]=self.arm
        r["rp5_identity"]="first-"+self.arm+"/"+FIX
        return r


def start():
    if "hold" not in BANK:
        lab=ReserveLab(JOB/"workers"/f"reserve-{os.getpid()}-{time.time_ns()}",FIX,True,BACKEND)
        BANK["hold"]=lab
        Finalize(None,lab.close,exitpriority=5)
    return BANK["hold"]


def audit(r,v,diag):
    lab=start()
    w=r["world"]
    arm=lab.arm
    assert arm==r["rp5_arm"] and not r["resource"] and lab.draw is None
    extra=extract(lab.menu_proof,r)
    assert extra["rp5_opens"]==diag["rp5_opens"]
    rows={}
    n,masked,denied,asked=0,0,0,0
    for e,t in zip(extra["rp5_trace"],diag["rp5_trace"],strict=True):
        assert t=={k:e[k] for k in t}
        assert dict(e["menu"])[e["id"]]==e["action"]
        assert not held(arm,e,e["action"]),(arm,e)
        rows[e["step"]]=e
        n+=e["boss"]==3
    for m in w["search_log"]:
        e=rows[m["step"]]
        if arm=="A" or e["boss"]==4:
            assert "rp5_rule" not in m
            continue
        q=m["rp5_rule"]
        assert q["mode"]=="ABC".index(arm)
        blocked=sorted(i for i,act in e["menu"] if held(arm,e,act))
        assert sorted(q["blocked"])==blocked
        assert dict(e["menu"])[q["before"]]==q["before_action"]
        assert dict(e["menu"])[m["actor"]]==q["chosen_action"] and m["actor"] not in blocked
        assert (q["before"]!=m["actor"])==(q["before"] in blocked)
        assert all(o["actions"][0] not in blocked for o in m["options"])
        denied+=int(q["before"] in blocked)
        masked+=len(blocked)
        asked+=1
    assert arm=="A" or asked>0
    v.update(rp5_identity=r["rp5_identity"],arm=arm,rp5_rule=dict(steps=n,asked=asked,masked=masked,
        denied=denied,proof=sig(extra),backend=sha(JOB/BACKEND/"backend.json")))


def run_arm(args):
    t,tag,arm,indices,folder=args
    gate(650000000)
    if folder=="control" and t["seed"]==1813446130:
        # RP1 predates SF8. Only this historical engineering prefix is forced.
        assert t["ref"]==read(JOB/"pilot/engineering.json")["refs"]["1813446130"]
        d=old_record(t["ref"])
        assert d["verified"] and "identity" not in d and d["seed"]==t["seed"]
        assert t["state"]==sig(point(d["world"])["ov_pre"])
    else:
        d=origin(t)
    lab=start()
    lab.arm=arm
    result=[]
    path=RES/folder/t["key"]/arm
    for i in indices:
        ref=one_chain(lab,t,d,tag,i,path,audit)
        assert read(open_pin(ref))["arm"]==arm
        result.append(ref)
    return result


def control(task):
    seed,arm,i=task
    spec=read(JOB/"pilot/pilotA"/str(seed)/"result.json")
    ref=spec["ref"]
    d=old_record(ref)
    p=point(d["world"])
    t=dict(seed=seed,ref=ref,id=FIX,key=str(seed),state=sig(p["ov_pre"]),original=d["status"],cut=p["step"])
    prev=next(x for x in spec["chains"] if x["index"]==i)
    file,=run_arm((t,prev["tag"],arm,[i],"control"))
    v=read(open_pin(file))
    first=v["bouts"][0]
    match=v["trace"]==prev["trace"]
    assert first["before"]==prev["bouts"][0]["before"]
    assert first["mark"]["hp"]==prev["bouts"][0]["mark"]["hp"]
    if arm=="A":
        assert match and len(v["bouts"])==len(prev["bouts"])
        for b,a in zip(v["bouts"],prev["bouts"],strict=True):
            assert all(a[k]==b[k] for k in a)
    if arm=="C":
        assert not first["drink"] and not first["discard"]
    if seed==1813772708 and arm=="A":
        assert tail(first["before"])=="available" and tail(first["after"])==("available" if i==0 else "spent")
    print(seed,arm,i,match,v["rp5_rule"]["denied"],first["drink"],first["discard"],v["cpu"],flush=True)
    return file


def main(stage,count):
    plan=read(PLAN)
    verify_backend()
    info=read(JOB/BACKEND/"backend.json")
    assert info["live"]["rule"]==plan["rule"]==sha(HERE/"rp_reserve5.rs")
    open_pin(info["proof3"])
    open_pin(info["collector"])
    if stage=="control":
        tasks=[(seed,a,i) for seed,i in [(1813772708,0),(1813772708,1),(1813446130,0),(2041022406,0),
                      (1920416960,0),(1921423620,0)] for a in "ABC"]
        refs=collect(control,tasks,count,"reserve-control",new_search=True)
        rows=[read(open_pin(k)) for k in refs]
        assert any(v["arm"]=="B" and v["rp5_rule"]["denied"] for v in rows)
    else:
        assert read(RES/"control.json.gz")["plan"]==pin(PLAN)
        assert stage in ("initial","refresh")
        panel=plan["reserve"]
        tag,n,arms=panel["tags"][int(stage=="refresh")]
        entries=[t for t in panel["entries"] if stage=="initial" or t["panel"]=="refresh"]
        tasks=[(t,tag,arm,range(i,i+4),stage) for i in range(0,n,4) for t in entries for arm in arms]
        refs=[v for group in collect(run_arm,tasks,count,"reserve-"+stage,new_search=True) for v in group]
        assert len(refs)==n*len(arms)*len(entries)
    print(put5(RES/(stage+".json.gz"),dict(refs=refs,plan=pin(PLAN),version=pin(JOB/BACKEND/"backend.json"),
                 script=sha(HERE/"rp_hold5.py"))),flush=True)


if __name__=="__main__":
    for name in sys.argv[2:]:
        main(name,int(sys.argv[1]))
