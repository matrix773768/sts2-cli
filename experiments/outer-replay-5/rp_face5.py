"""Small second-Queen-only target restriction. New keys, separate from both primary diagnostics."""
from domain5 import *
from rp_policy5 import variant,fingerprint,compile_native,once
from rp_batch5 import *
from rp_history5 import history
from rp_queen5 import targets
from rp_features3 import structure,digest,public
import re

FACE=JOB/"face"
ALT="stage5q"
LOCK=DESIGN/"queen.json.gz"
COND='encounter.is_some_and(|e|e.2==4 && e.0=="QUEEN_BOSS")'
MASK=r"""
    // Native roster order is fixed at encounter generation and is checked
    // independently. Require the same hand slot in the actual legal menu.
    if mode==1 {
        return match v.menu[i] {
            PlayCard{hand_idx,target:Some(0)}=>v.menu.iter().enumerate().any(|(j,a)|
                v.masked!=Some(j) && matches!(a,PlayCard{hand_idx:h,target:Some(1)} if *h==hand_idx)),
            _=>false
        };
    }
"""


def lock():
    gate(250000000)
    reasons=read(JOB/"history/targeting.json.gz")
    assert len(reasons["replay"])==108
    known=defaultdict(dict)
    count=Counter()
    for f,o,k,t in history():
        if f!="confirm" or len(t["bouts"])<2 or t["bouts"][1]["mark"]["enemy"]!="QUEEN_BOSS":
            continue
        known[t["seed"]][k]=t["origin"]
        count[k]+=1
    # Two engineering parents, and the most frequently reached old parent
    # per other world. No selection on the new comparison.
    entries=[]
    for seed,roots in sorted(known.items()):
        ids=sorted(roots,key=lambda k:(-count[k],k))
        for k in ids[:2 if seed==2041022406 else 1]:
            ref=roots[k]
            d=old_record(ref)
            w=d["world"]
            row=point(w)
            p=public(row["ov_pre"],w["rows"],row["step"])
            entries.append(dict(key=k,seed=seed,ref=ref,state=sig(row["ov_pre"]),cut=row["step"],id=FIX,
                    public_hash=digest(p),original=d["status"],mechanism=structure(p),old_reach=count[k]))
    assert len(entries)==4 and len(known)==3
    print(put5(LOCK,dict(entries=entries,time=now().isoformat(),stimulus=pin(JOB/"history/targeting.json.gz"),
        tag="rp5-target-only",n=16,arms=["A","Q"],code=sha(HERE/"rp_face5.py"),
        rule="Only in the final Queen fight suppress a single-target play on the minion if the same hand index can legally target Queen. Keep the best unblocked prior and rerun O96-SF8.",
        selection="H and M high-HP engineering parents, most frequently reached old identity per other Queen world",
        target="paired delivery and body progress; chain swaps; conditional on unchanged first reach; no extra search dose")))


def build():
    gate(1400000000)
    verify_backend()
    spec=sealed()
    template=read(JOB/"stage5b/backend.json")
    folder=JOB/ALT
    folder.mkdir(exist_ok=True)
    assert not (folder/"backend.json").exists()
    src=SECOND/"stage2/source"
    tree=folder/"source"
    if not tree.exists():
        shutil.copytree(src,tree)
    assert fingerprint(src)==template["live"]["input"]
    name="src/bin/collect.rs"
    text=variant((src/name).read_text("utf8"))
    oldsite='steps>=force_len && encounter.is_some_and(|e|e.2==3)'
    assert text.count(oldsite)==2
    text=text.replace(oldsite,"steps>=force_len && "+COND)
    text=once(text,"assert!(rp5_mode<=2);","assert!(rp5_mode<=1);")
    text=text[:text.index("    let slot=match v.menu[i] {",text.index("fn rp5_forbid("))]+MASK+"""
    false
}

"""+text[text.index("fn rp5_allowed("):]
    (tree/name).write_bytes(text.encode())
    after=fingerprint(tree)
    assert [k for k,h in after["files"].items() if template["live"]["input"]["files"].get(k)!=h]==[name]
    exe=compile_native(tree/"Cargo.toml","rep_tp8_pool",2,JOB/"target5q-live")
    new=folder/exe.name
    assert not new.exists()
    shutil.copyfile(exe,new)
    assert after==fingerprint(tree)
    print(put5(folder/"backend.json",dict(collector=pin(new),proof3=template["proof3"],proof=template["proof"],
        live=dict(input=template["live"]["input"],output=after,binary=pin(new),patch=sha(HERE/"rp_face5.py"),
            cargo=pin(tree/"Cargo.lock"),base=spec["collector"]),control=pin(LOCK))),flush=True)


class FocusLab(Lab2):
    focus="A"
    def begin_exchange(self,job,arm,**kw):
        assert self.who==FIX and self.draw and kw.get("budget",96)==96
        return super().begin_exchange(dict(job,rp5_mode=int(self.focus=="Q")),arm,**kw)
    def play(self,*a,**kw):
        r=super().play(*a,**kw)
        r["rp5_target"]=self.focus
        return r


def worker():
    if "focus" not in BANK:
        # The stock independent proof remains primary. The instrumented menu
        # proof below operates in its own process and comparison.
        lab=FocusLab(JOB/"workers"/f"focus-{os.getpid()}-{time.time_ns()}",FIX,True,ALT)
        trace=lab.boundary_proof
        lab.boundary_proof=Proof(open_pin(read(JOB/VERSION/"backend.json")["proof3"]),False)
        lab.boundary_proof.check=lab.bound(lab.boundary_proof.check)
        BANK.update(focus=lab,menu=trace)
        for ob in (lab,trace):
            Finalize(None,ob.close,exitpriority=5)
    return BANK["focus"]


def review(r,v,diag):
    arm=r["rp5_target"]
    extra=extract(BANK["menu"],r)
    assert extra["rp5_opens"]==diag["rp5_opens"]
    by={e["step"]:e for e in extra["rp5_trace"]}
    plays=targets(r,extra)
    assert arm=="A" or all(e["target"]!=0 or not e["swap"] for e in plays)
    replaced=0
    for m in r["world"]["search_log"]:
        e=by[m["step"]]
        if arm=="A" or e["boss"]!=4:
            assert "rp5_rule" not in m
            continue
        assert e["enemy"]=="QUEEN_BOSS" and m["rp5_rule"]["mode"]==1
        menu=dict(e["menu"])
        banned=[i for i,act in menu.items() if act.startswith("PlayCard") and "target: Some(0)" in act
                and act.replace("target: Some(0)","target: Some(1)") in menu.values()]
        assert m["rp5_rule"]["blocked"]==banned and m["actor"] not in banned
        assert all(q["actions"][0] not in banned for q in m["options"])
        replaced+=int(m["rp5_rule"]["before"]!=m["actor"])
    v.update(target=arm,replaced=replaced,both=plays,menu=sig(extra),stage=sha(JOB/ALT/"backend.json"))


def run(args):
    t,tag,ids=args
    gate(300000000)
    d=origin(t)
    lab=worker()
    refs=[]
    for j in ids:
        pair=[]
        for arm in "AQ":
            lab.focus=arm
            ref=one_chain(lab,t,d,tag,j,FACE/t["key"]/arm,review)
            val=read(open_pin(ref))
            assert val["target"]==arm
            pair.append(val)
            refs.append(ref)
        a,b=pair
        assert a["bouts"][0]==b["bouts"][0] and a["moves"]==b["moves"]
        if len(a["bouts"])>1:
            assert a["bouts"][1]["actual"]==b["bouts"][1]["actual"]
        else:
            assert a["trace"]==b["trace"]
    return refs


if __name__=="__main__":
    if sys.argv[1]=="plan":
        lock()
    elif sys.argv[1]=="build":
        build()
    else:
        d=read(LOCK)
        assert read(JOB/ALT/"backend.json")["control"]==pin(LOCK)
        tasks=[(t,d["tag"],range(i,i+4)) for i in range(0,d["n"],4) for t in d["entries"]]
        done=collect(run,tasks,int(sys.argv[1]),"queen-small",new_search=True)
        print(put5(FACE/"complete.json.gz",dict(plan=pin(LOCK),refs=[k for group in done for k in group])))
