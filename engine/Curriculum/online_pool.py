"""Fixed and committed online roots for synchronous REP-4A.1."""
from collections import Counter
import hashlib
import json
import random
import struct
from session import REPO, NATIVE

OUT = REPO/"experiments/m1-rep-4a1"
FIXED = OUT/"fixed.json.gz"
EXE = NATIVE.with_name("rep4a1.exe")
SOURCE = "81760c4be64887f47dcea36a36306f4860cfb52b22880e15d0af9548111d7411"
LIMITS = {1:1000,2:1000,3:500}

def identify(root, policy):
    prefix=root["prefix"]
    digest=hashlib.sha256(struct.pack(f"<{len(prefix)}I",*prefix)).hexdigest()
    return dict(root,id=f"{root['seed']}/{digest}",prefix_len=len(prefix),policy=policy)

def eligible(roots):
    return {"C":roots,"B":[r for r in roots if r["act"]>=2 or r["boss"]>0]}

def harvest(rows, policy):
    result=[]
    for row in rows:
        if "entries" not in row:
            continue
        if row["task"]!="A" or row["status"] not in ("Death","Victory") or not row["valid"]:
            raise ValueError("invalid online root source")
        tape=row["tape"]
        assert len(tape)==row["steps"]
        for entry in row["entries"]:
            pos=entry["pos"]
            assert 0<pos<len(tape) and (entry["act"]>=2 or entry["room"]=="Elite" or entry["boss"])
            facts={k:entry[k] for k in ("act","floor","room","boss","enc")}
            result.append(identify(dict(**facts,seed=row["seed"],prefix=tape[:pos]),policy))
    return result

def retain(roots, additions):
    # FIFO within each act; boss reservations survive a flood of ordinary rooms.
    seen={r["id"] for r in roots}
    merged=list(roots)
    for r in additions:
        if r["id"] not in seen:
            seen.add(r["id"])
            merged.append(r)
    kept=[]
    for act,cap in LIMITS.items():
        group=[r for r in merged if r["act"]==act]
        boss_stages=(3,4) if act==3 else (act,)
        reserved=set()
        for stage in boss_stages:
            bosses=[r["id"] for r in group if r["boss"]==stage]
            reserved.update(bosses[-(cap//(4*len(boss_stages))):])
        regular=[r for r in group if r["id"] not in reserved]
        retained=reserved | {r["id"] for r in regular[-(cap-len(reserved)):]}
        kept.extend(r for r in group if r["id"] in retained)
    return kept

class Draws:
    """One rollout can use each dynamic root once per task before falling back."""
    def __init__(self,fixed,committed,rng):
        self.fixed=fixed
        self.available=eligible(committed)
        self.remaining={}
        self.rng=rng
        self.rows=[]
    def pick(self,task):
        candidates=self.available[task]
        if task not in self.remaining:
            self.remaining[task]=list(candidates)
        online=self.remaining[task]
        if self.rng.random()<.5 and online:
            i=self.rng.randrange(len(online))
            online[i],online[-1]=online[-1],online[i]
            root=online.pop()
            source="dynamic"
        else:
            root=self.rng.choice(self.fixed[task])
            source="fixed"
        self.rows.append((task,source,root["id"],root["seed"],root["act"]))
        return root
    def report(self):
        result={}
        for t in "BC":
            for name in ("fixed","dynamic"):
                rows=[r for r in self.rows if r[:2]==(t,name)]
                result[f"{t}/{name}"]=dict(n=len(rows),worlds=len({r[3] for r in rows}),
                    roots=dict(Counter(r[2] for r in rows)),acts=dict(Counter(r[4] for r in rows)))
        return result

def validate(roots):
    by_act=Counter(r["act"] for r in roots)
    if any(k not in LIMITS or v>LIMITS[k] for k,v in by_act.items()):
        raise ValueError("online act capacity")
    if len({r["id"] for r in roots})!=len(roots):
        raise ValueError("duplicate online roots")
    for r in roots:
        if identify(r,r["policy"])!=r or len(r["policy"])!=64:
            raise ValueError("invalid stored online root")

def fingerprint(value):
    """Hash tensor bytes and nested state with explicit type and length boundaries."""
    import torch
    h=hashlib.sha256()
    def chunk(tag,raw):
        h.update(tag)
        h.update(len(raw).to_bytes(8,"little"))
        h.update(raw)
    def visit(x):
        if torch.is_tensor(x):
            chunk(b"T",str((x.dtype,tuple(x.shape))).encode())
            chunk(b"V",x.detach().cpu().contiguous().numpy().tobytes())
        elif isinstance(x,dict):
            chunk(b"D",str(len(x)).encode())
            for k in sorted(x,key=repr):
                visit(k)
                visit(x[k])
        elif isinstance(x,(list,tuple)):
            chunk(b"L" if isinstance(x,list) else b"Q",str(len(x)).encode())
            for v in x:
                visit(v)
        else:
            chunk(b"S",repr(x).encode())
    visit(value)
    return h.hexdigest()

def check_restore(cp,net,opt,rng,choose,pool_rng,state,out,migrate):
    from session import save, torch
    fields={"model":net.state_dict(),"optimizer":opt.state_dict(),"cpu_rng":torch.get_rng_state(),
        "cuda_rng":torch.cuda.get_rng_state(),"rng":rng.getstate(),"choose":choose.getstate()}
    if not migrate:
        fields["pool_rng"]=pool_rng.getstate()
    hashes={}
    for name,value in fields.items():
        hashes[name]=fingerprint(value)
        if hashes[name]!=fingerprint(cp[name]):
            raise RuntimeError("restore mismatch: "+name)
    hashes["roots"]=fingerprint(state["online_roots"])
    hashes["pool_rng"]=fingerprint(pool_rng.getstate())
    save(out/f"identity-{state['update']}.json",dict(migration=migrate,total=state["total"],seed=state["seed"],
        count=len(state["online_roots"]),hashes=hashes))
