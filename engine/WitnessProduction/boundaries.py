"""Index all exact same-history C continuations, including unsuccessful and identical suffixes."""
import hashlib
import sqlite3
import struct
import time
from collections import Counter
from config import *

DB=OUT/"boundary-occurrences.sqlite"

def build():
    start=time.perf_counter()
    db=sqlite3.connect(DB)
    db.executescript("""
    create table if not exists collection(name text primary key,qa text);
    create table if not exists tap(part text,root text,h integer,ckey blob,path blob,within_step integer,
      episode text,ordinal integer,suffix_path blob,next_action integer,win integer,reward real,
      primary key(episode,ordinal)) without rowid;
    """)
    for p in sorted((OUT/"receipts").glob("*.json")):
        name=p.stem
        if db.execute("select 1 from collection where name=?",(name,)).fetchone():continue
        directory=OUT/"collections"/name
        arc=Archive(directory)
        local=sqlite3.connect(f"file:{(directory/'index.sqlite').as_posix()}?mode=ro",uri=True)
        try:
            keys={(e,i):bytes.fromhex(k) for e,i,k in local.execute("select ep,ordinal,key from edge where kind='C'")}
        finally:local.close()
        qa=Counter();batch=[]
        for file in sorted(set(v[0] for v in arc.index["episodes"].values())):
            for rec in arc.shard(file):
                ep=rec["episode"]
                if name.startswith("follow-") and not ep["source"].startswith("retest-"):continue
                seq=ep["steps"];data=b"".join(struct.pack("<I",s["native"]) for s in seq)
                endpath=hashlib.sha256(data).digest()
                stream=hashlib.sha256();offset=0
                prev=None;ordinal=0
                for bi,(k,c) in enumerate(ep["boundaries"]):
                    if c["draw"]<0:continue
                    end=4*(k+1);stream.update(data[offset:end]);offset=end
                    ordinal=ordinal+1 if k==prev else 0;prev=k
                    batch.append((split(ep["world"]),ep["root"],ep["policy"]["pct"],keys[ep["id"],bi],
                            stream.digest(),ordinal,ep["id"],bi,endpath,seq[k+1]["native"] if k+1<len(seq) else None,
                            int(ep["status"]=="BattleVictory"),ep["reward"]))
                # Mark unsupported target attribution in the read layer if a transient target
                # is absent from both endpoints. The complete native events are always present.
                by_step={}
                for k,c in ep["boundaries"]:by_step.setdefault(k,[]).append(c)
                for i,(s,parts) in enumerate(zip(seq,rec["events"]["steps"],strict=True)):
                    ends=by_step.get(i,[])
                    ids=set(s["enemy_ids"])
                    if i+1<len(seq):ids.update(seq[i+1]["enemy_ids"])
                    for c in ends:ids.update(c["ids"])
                    for _,events in parts:
                        for uid,who,old,new,*_ in events:
                            if who!="player" and uid not in ids:
                                qa["events_unbound_even_in_full_step"]+=1
        with db:
            db.executemany("insert into tap values(?,?,?,?,?,?,?,?,?,?,?,?)",batch)
            db.execute("insert into collection values(?,?)",(name,json.dumps(qa)))
    db.execute("create index if not exists tap_compare on tap(part,root,h,ckey,path,within_step)")
    db.execute("create index if not exists tap_key on tap(part,ckey)")
    db.commit()
    def scalar(q):return db.execute(q).fetchone()[0]
    db.execute("""create temp table cohorts as select part,root,h,ckey,path,within_step,count(*) n,
        count(distinct suffix_path) suffixes,count(distinct win) wins,count(distinct reward) rewards
        from tap group by part,root,h,ckey,path,within_step""")
    result=dict(seconds=time.perf_counter()-start,occurrences=scalar("select count(*) from tap"),
                same_input=scalar("select count(*) from cohorts where n>=2"),
                divergent=scalar("select count(*) from cohorts where suffixes>=2"),
                changed_reward=scalar("select count(*) from cohorts where rewards>=2"),
                win_and_loss=scalar("select count(*) from cohorts where wins>=2"),
                by_partition=db.execute("select part,count(*),sum(n>=2),sum(suffixes>=2),sum(wins>=2) from cohorts group by part").fetchall(),
                integrity=scalar("pragma integrity_check"))
    db.close()
    save_json(OUT/"boundary-stats.json",result)
    print(result,flush=True)

if __name__=="__main__":build()
