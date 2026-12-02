"""Re-execute frozen physical scripts, certify every HP write and bind all R3 frames."""
from collections import Counter,defaultdict
import time,sqlite3
from demand_config import *
from native_jobs import Dataset,workers,script
from native_build import EXE
from archive import record,unpack
from measure import segment
from cache_inputs import frame

def certify():
    start=time.monotonic();ds=Dataset();counts=Counter()
    # The first pass recovered raw frozen inputs. Its supervision is discarded.
    previous=OUT.parent/"rep9d0-v1"/"input-index.json"
    published=REPO/"experiments/m1-rep-9d0/cache-index.json"
    if published.exists() and name!="rep9d0-hp-v2":previous=published
    index=js(previous) if previous.exists() else snapshot()
    store=Frames(index);db=sqlite3.connect(OUT/"certified-inputs.sqlite")
    db.execute("create table if not exists frame(ep,ordinal,ref,off,size,raw,primary key(ep,ordinal)) without rowid")
    forbidden={k for k, in ds.db.execute("select key from public_state where part='validation'")}
    for part in ("validation","learning"):
        gs=gz(OUT/(part+"-groups.json.gz"));by_ep=defaultdict(list);drop=set()
        for gi,g in enumerate(gs):
            for r in g["routes"]:by_ep[r["ep"]].append((gi,r))
        def location(eid):
            coll=ds.db.execute("select coll from episode where id=?",(eid,)).fetchone()[0]
            return coll,ds._archive(coll).index["episodes"][eid][0]
        order=sorted(by_ep,key=location)
        with workers(exe=EXE,scratch=OUT) as w:
            for off in range(0,len(order),8):
                batch=[];jobs=[]
                for eid in order[off:off+8]:
                    item=ds.source(part,eid);ep=item["episode"]
                    j=dict(item["job"],prefix=item["root"]["prefix"],script=script(ep,len(ep["steps"])),witness=True,effect_events=True,sample=True,eval=False)
                    batch.append((eid,item,j));jobs.append(j)
                for (eid,item,j),directory in zip(batch,w.collect(jobs),strict=True):
                    ref=item["episode"];row=js(directory/"episodes.json")[0]
                    assert row["valid"] and row["script_hits"]==row["steps"]==len(ref["steps"])
                    assert (row["actions_hash"],row["settled"],row["reward"])==(ref["hash"],ref["settled"],ref["reward"])
                    rec=unpack(record(item["root"],"latest","measure",j,row,"REP9D0"))
                    ep=rec["episode"];ep["ordinary_labels"]=item["root"]["room"]!="Boss"
                    need=set()
                    for gi,r in by_ep[eid]:
                        g=gs[gi];bi,end,h,before,z=segment(ep,rec["events"]["steps"],r["i"])
                        assert (bi,end,h,z["damage"])==(r["bi"],r["j"],g["horizon"],r["a"])
                        ss=ep["steps"][r["i"]:end]
                        r.update(archive_l=r["l"],l=z["player_hit_loss"],before=before,keys=[s["key"] for s in ss],
                            chosen=[s["chosen_slot"] for s in ss],physical=[[p[2] for p in s["physical"]] for s in ss],
                            logits=[s["logits"] for s in ss],effects=z)
                        counts["archive_loss_corrections"]+=r["l"]!=r["archive_l"]
                        counts["old_hit_loss_corrections"]+=r["l"]!=z["legacy_hit_loss"]
                        if part=="learning" and forbidden.intersection(r["keys"]):drop.add(gi)
                        need.update(range(r["i"],end))
                    pos=0;binary=(directory/"rollout.bin").read_bytes()
                    for i,s in enumerate(ref["steps"]):
                        choice,physical,blob,pos=frame(binary,pos)
                        if i not in need:continue
                        assert choice==s["chosen_slot"] and [list(x) for x in physical]==s["physical"]==ep["steps"][i]["physical"]
                        assert s["key"]==ep["steps"][i]["key"] and s["logits"]==ep["steps"][i]["logits"]
                        try:
                            old=store.read(eid,i);assert blob==old
                            counts["cache_hits"]+=1
                        except KeyError:
                            db.execute("insert or ignore into frame values(?,?,null,0,?,?)",(eid,i,len(blob),blob))
                            counts["new_frames"]+=1
                    assert pos==len(binary);counts["verified_episodes"]+=1
                db.commit()
                if off%256==0:print(part,off,len(order),dict(counts),flush=True)
        kept=[]
        for gi,g in enumerate(gs):
            x,y=g["routes"];trade=(x["a"]-y["a"])*(x["l"]-y["l"])>0
            if gi not in drop and trade and x["physical"][0]==y["physical"][0]:
                kept.append(g)
        zipout(OUT/("train.json.gz" if part=="learning" else "validation-certified.json.gz"),kept)
        counts[part+"_groups"]=len(kept)
        counts[part+"_overlap"]=len(drop)
    ds.close();db.close();store.close()
    index["segments"].append(assets.entry(OUT/"certified-inputs.sqlite"));save(OUT/"input-index.json",index)
    save(OUT/"cache.json",dict(counts=counts,seconds=time.monotonic()-start))
if __name__=="__main__":certify()
