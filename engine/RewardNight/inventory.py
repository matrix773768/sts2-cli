"""Four independent exposure limits. A reservation is durable before native execution."""
import random
import sqlite3
from collections import Counter, defaultdict, deque
from night_inputs import *

class Inventory:
    def __init__(self):
        self.byid={}
        self.seen=set()
        self.paths=set()
        cat={r["root"]:r for r in zipped(OLD/"catalog.json.gz")}
        hp={r["root"]:r for r in zipped(OLD/"census-0.json.gz")}
        for r in zipped(OLD/"course-roots.json.gz"):
            # 9B fresh worlds were reserved explicitly for training. Keep older lineage out of this run.
            if r["stock"]!="9B" or r["seed"]%19==0:continue
            k=r["id"]; self.add(r|dict(build=cat[k]["build"],h0=hp[k]["run_hp"],max_hp=hp[k]["max_hp"]))
        self.refresh()
        self.db=sqlite3.connect(LOG/"course.sqlite")
        self.db.execute("create table if not exists draw (u integer, w integer, b text, a text, r text, stage text, hp integer)")
        self.total=[Counter() for _ in range(4)]
        for i,key in enumerate(("w","b","a","r")):
            self.total[i].update(dict(self.db.execute(f"select {key},count(*) from draw group by {key}")))
        self.window=None
        self.partial=[Counter() for _ in range(4)]

    def add(self,r):
        if r["id"] in self.byid:raise ValueError("duplicate donor")
        identity=stable(r["seed"],r["prefix"],r["history"])
        if identity in self.seen:return
        self.seen.add(identity); self.byid[r["id"]]=r
        if getattr(self,"window",None) is not None:self.pools[stage(r)].append(r["id"])

    def refresh(self):
        for p in sorted((LOG/"supply/training_worlds").glob("*.json.gz")):
            if p in self.paths:continue
            for r in zipped(p)["roots"]:self.add(r)
            self.paths.add(p)

    @staticmethod
    def keys(r):
        return (r["seed"],r["build"],r["ancestor"],r["id"])

    def begin(self,u,rng,lengths):
        self.u=u;self.rng=rng;self.lengths=lengths
        win=(u-1)//CFG["window_updates"]
        if win!=self.window:
            self.refresh(); self.window=win
            self.partial=[Counter() for _ in range(4)]
            for i,key in enumerate(("w","b","a","r")):
                self.partial[i].update(dict(self.db.execute(f"select {key},count(*) from draw where u>=? group by {key}",(1+win*CFG["window_updates"],))))
            self.pools=defaultdict(deque)
            ids=list(self.byid);random.Random(100384+win).shuffle(ids)
            for rid in ids:self.pools[stage(self.byid[rid])].append(rid)
        self.issued=[]; self.frames=Counter()

    def allowed(self,keys):
        return all(a[k]<x and b[k]<y for k,a,b,x,y in zip(keys,self.partial,self.total,CFG["limits_window"],CFG["limits_all_night"]))

    def get(self):
        stages=[s for s,pool in self.pools.items() if pool]
        while stages:
            # Normalize available late strata together when Boss4 is temporarily exhausted.
            late=[s for s in stages if s!="act1"]
            if not late:
                self.refresh()
                late=[s for s,pool in self.pools.items() if pool and s!="act1"]
                if not late:raise RuntimeError("all late inventories exhausted")
                stages=[s for s,pool in self.pools.items() if pool]
            missing=sum(q for s,q in CFG["frame_shares"].items() if s not in stages)
            weights=[(CFG["frame_shares"][s]+(missing/len(late) if s in late else 0))/max(1,self.lengths.get(s,24)) for s in stages]
            st=self.rng.choices(stages,weights)[0];pool=self.pools[st]
            while pool:
                rid=pool.popleft();r=self.byid[rid];keys=self.keys(r)
                if not self.allowed(keys):continue
                for i,k in enumerate(keys):
                    self.partial[i][k]+=1;self.total[i][k]+=1
                if self.allowed(keys):pool.append(rid)
                h=self.rng.choices([0,75,100],CFG["hp_shares"][st])[0] if st.startswith("boss") else 0
                self.issued.append((self.u,*keys,st,h))
                return {k:r[k] for k in ("id","seed","enc","act","floor","room","boss","prefix","assist")}|dict(pct=h,reward_version=CFG["reward"])
            stages.remove(st)
        raise RuntimeError("eligible inventory exhausted before next window")
    def reserve(self):
        with self.db:self.db.executemany("insert into draw values (?,?,?,?,?,?,?)",self.issued)
        self.issued.clear()
    def report(self):
        active=Counter(stage(r) for r in self.byid.values() if self.allowed(self.keys(r)))
        counts=self.total[0];n=sum(counts.values())
        return dict(available_unique_roots=active,catalog=len(self.byid),worlds=len(counts),builds=len(self.total[1]),families=len(self.total[2]),draws=n,
                    effective_worlds=n*n/max(1,sum(v*v for v in counts.values())),max_world_share=max(counts.values(),default=0)/max(1,n),
                    maxima=[max(c.values(),default=0) for c in self.total],new_donor_shards=len(self.paths))
