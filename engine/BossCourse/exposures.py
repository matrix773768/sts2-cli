"""Persistent four-level quotas. Reservations survive retries and count until the budget is reset."""
import json
import random
import sqlite3
from collections import Counter
from common import digest

LEVELS=("world","build","ancestor","root")
LIMITS=dict(world=16,build=8,ancestor=12,root=4)

class ExposureLedger:
    def __init__(self,path,catalog,limits):
        self.db=sqlite3.connect(path,timeout=60)
        self.catalog=catalog
        self.limits={k:limits[k] for k in LEVELS}
        self.db.executescript("""
        create table if not exists configuration (id integer primary key, identity text not null);
        create table if not exists draw (slot text primary key, stage integer, hp integer,
          world integer, build text, ancestor text, root text, rng integer, completed text);
        """)
        token=digest([catalog,self.limits])
        with self.db:
            self.db.execute("insert or ignore into configuration values (1,?)",(token,))
            if self.db.execute("select identity from configuration").fetchone()[0]!=token:
                raise ValueError("course or quota identity changed")

    def reserve(self,requests):
        """Each slot is an idempotent logical exposure. Lack of stock never relaxes a cap."""
        result=[];self.db.execute("begin immediate")
        try:
            held={r[0]:r[1:] for r in self.db.execute("select slot,stage,hp,world,build,ancestor,root,rng from draw")}
            counts={k:Counter() for k in LEVELS};arms=Counter()
            for stage,h,world,build,ancestor,root,rng in held.values():
                for k,v in zip(LEVELS,(world,build,ancestor,root)):counts[k][v]+=1
                arms[root,h]+=1
            pools={}
            for s in (2,3,4):
                rows=[r for r in self.catalog if r["stage"]==s]
                random.Random(900+s).shuffle(rows)
                pools[s]=rows
            for slot,s,h in requests:
                if h not in (75,100):raise ValueError("unsupported course condition")
                if slot in held:
                    row=held[slot]
                    if row[:2]!=(s,h):raise ValueError("slot identity changed")
                else:
                    best=None;score=None
                    for r in pools[s]:
                        n=tuple(counts[k][r[k]] for k in LEVELS)
                        if any(v>=self.limits[k] for k,v in zip(LEVELS,n)):continue
                        rank=(*n,arms[r["root"],h])
                        if score is None or rank<score:score=rank;best=r
                    if best is None:
                        result.append(None);continue
                    rng=int(digest(slot)[:15],16)
                    row=(s,h,*(best[k] for k in LEVELS),rng)
                    self.db.execute("insert into draw values (?,?,?,?,?,?,?,?,null)",(slot,*row))
                    held[slot]=row
                    for k in LEVELS:counts[k][best[k]]+=1
                    arms[best["root"],h]+=1
                result.append(dict(slot=slot,stage=s,hp=h,root=row[-2],rng=row[-1]))
            self.db.commit()
        except BaseException:
            self.db.rollback();raise
        return result

    def finish(self,slot,receipt):
        with self.db:
            cur=self.db.execute("update draw set completed=? where slot=? and (completed is null or completed=?)",
                                (receipt,slot,receipt))
            if cur.rowcount!=1:raise ValueError("missing reservation or conflicting result")
