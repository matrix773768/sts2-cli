"""Measure the released collections, using global signature and exact episode identity."""
import sqlite3
from collections import Counter
from config import *
from catalog import DB,FEATURES

def read_json(p):return json.loads(p.read_bytes())
def rows(db,q):return list(map(list,db.execute(q)))
def one(db,q):return db.execute(q).fetchone()[0]

def main():
    db=sqlite3.connect(f"file:{DB.as_posix()}?mode=ro",uri=True)
    db.create_function("unhex",1,bytes.fromhex)
    db.execute("attach ? as legacy",(f"file:{(OLD/'witness-v01.sqlite').as_posix()}?mode=ro",))
    pieces=[read_json(p) for p in sorted((OUT/"receipts").glob("*.json"))]
    local=[json.loads(r[0]) for r in db.execute("select stats from collection")]
    masks="|".join(f"max(mask&{1<<i})" for i in range(5))
    db.execute(f"""create temp table uniq as select min(n) n,{masks} mask,max(full) as is_full,
       max(features) features,count(*) partitions from route group by sig""")
    output=dict()
    output["global"]=dict(episodes=one(db,"select count(*) from episode"),roots=one(db,"select count(*) from root"),
          physical=one(db,"select count(distinct physical) from root"),
          encounters=one(db,"select count(*) from (select world,act,floor,room,enc from root group by 1,2,3,4,5)"),
          worlds=one(db,"select count(distinct world) from root"),builds=one(db,"select count(distinct build) from root"),
          ancestors=one(db,"select count(distinct family) from root"),decisions=one(db,"select sum(steps) from episode"),
          states=one(db,"select count(distinct key) from public_state"),
          key_projection_collisions=one(db,"select count(*) from (select key from public_state group by key having count(distinct projection)>1)"),
          C=one(db,"select count(distinct key) from boundary"),routes=one(db,"select count(*) from uniq"),
          witnesses=one(db,"select count(*) from uniq where mask>0"),complete_turns=one(db,"select sum(is_full) from uniq"),
          improved_groups=one(db,"select count(*) from improved"),
          shared_independent_route_signatures=one(db,"select sum(partitions>1) from uniq"),
          old_signature_overlap=one(db,"select count(*) from legacy.route l where exists(select 1 from route r where r.sig=unhex(l.sig) and r.mask>0)"),
          eligible_vs_old=one(db,"select count(*) from uniq where mask>0")-one(db,"select count(*) from legacy.route l where exists(select 1 from route r where r.sig=unhex(l.sig) and r.mask>0)"))
    assert output["global"]["key_projection_collisions"]==0
    output["global"]["classes"]={letter:one(db,f"select count(*) from uniq where mask&{1<<i}") for i,letter in enumerate("ABCDE")}
    output["global"]["effects"]={key:one(db,f"select count(*) from uniq where mask>0 and features&{1<<i}") for i,key in enumerate(FEATURES)}
    output["global"]["single_down"]=one(db,"select count(*) from uniq where n=1 and features&1")
    output["global"]["multi_down"]=one(db,"select count(*) from uniq where n>1 and features&1")
    output["global"]["zero_loss_complete"]=one(db,"select count(*) from uniq where is_full and features&32")
    output["lengths"]=rows(db,"select n,count(*) from uniq where mask>0 group by n")
    output["split_roots"]=rows(db,"""select e.part,count(distinct r.id),count(distinct r.world),count(distinct r.build),
          count(distinct r.family),count(*),sum(e.steps),sum(e.win)
          from episode e join root r on r.id=e.root group by e.part""")
    output["split_routes"]=rows(db,"select part,count(*),sum(mask>0),sum(full) from route group by part")
    output["split_groups"]=rows(db,"select c.part,count(*) from improved g join collection c on c.id=g.coll group by c.part")
    output["split_coverage"]=rows(db,"""select e.part,count(distinct r.enc),count(distinct r.h),
        min(e.steps),max(e.steps) from episode e join root r on r.id=e.root group by e.part""")
    output["strata"]=rows(db,"select act,room,count(*),count(distinct world),count(distinct build) from root group by act,room")
    output["boss"]=rows(db,"select boss,h,count(*),count(distinct world),count(distinct build) from root where room='Boss' group by boss,h")
    output["sources"]=rows(db,"select stock,origin,h,count(*),count(distinct world) from root group by stock,origin,h")
    output["outcomes"]=rows(db,"select source,count(*),sum(win),sum(steps) from episode group by source")
    output["improvement_horizons"]=rows(db,"select horizon,count(*) from improved group by horizon")
    output["local_sum"]={k:sum(x[k] for x in local) for k in ("states","routes","full_turns","witnesses","improved_groups","all_comparable","occurrences")}
    output["integrity"]=one(db,"pragma integrity_check")
    db.close()
    totals=Counter();pairs=Counter();hp=Counter();compared=set()
    for stat in pieces:
        name=stat["name"]
        t=read_json(OUT/"raw-qa"/(name+".json"));totals.update(t["counts"]);pairs.update(t["pairs"]);hp.update(t["entry_hp_by_decile_and_floor"])
        # Deduplicate greedy comparison groups across repeated template controls.
        p=OUT/"collections"/name/"index.sqlite"
        con=sqlite3.connect(f"file:{p.as_posix()}?mode=ro",uri=True)
        compared.update(con.execute("""select c.root,c.h,r.state,r.horizon from comparison c join route r on r.id=c.route
               group by c.root,c.h,r.state,r.horizon having count(*)>1 and max(c.greedy)=1"""))
        con.close()
    output["global"]["comparable_groups"]=len(compared)
    G=output["global"]
    assert totals["episodes"]==G["episodes"] and totals["decisions"]==G["decisions"]
    output.update(audited_counts=totals,paired_breadth=pairs,entry_hp_deciles=hp)
    timing={}
    for mode,filtered in (("breadth",[s for s in pieces if not s["name"].startswith("follow-")]),
                ("follow",[s for s in pieces if s["name"].startswith("follow-")]),("all",pieces)):
        f=sorted(filtered,key=lambda s:s["finish"])
        begin=min(s["start"] for s in f);wall=f[-1]["finish"]-begin
        cells=[];prev=begin
        for i in range(4):
            part=f[len(f)*i//4:len(f)*(i+1)//4];end=part[-1]["finish"];span=end-prev;prev=end
            cells.append(dict(shards=len(part),wall=span,battles=sum(s["battles"] for s in part),decisions=sum(s["decisions"] for s in part)))
        timing[mode]=dict(start=begin,wall=wall,shards=len(f),quartiles=cells)
        timing[mode].update({key:sum(s[key] for s in f) for key in
               ("battles","decisions","prefix","hits","raw_bytes","bytes","publish_s","collect_pack_s","archive_s","index_s")})
        hw=[h for s in f for h in s["capture_resources"]]
        timing[mode].update(archive_parts=sum(s["shards"] for s in f),peak_capture_tree=max(h["peak_ws"] for h in hw),
                max_python_resident_after_index=max(s["python_ws_after_index"] for s in f),min_free_disk=min(s["disk_free"] for s in f),
                python_capture_cpu=sum(h["cpu_python"] for h in hw),native_cpu=sum(h["cpu_workers"] for h in hw),
                capture_logical_read=sum(h["io_read"] for h in hw),capture_logical_write=sum(h["io_write"] for h in hw))
    output["timing"]=timing
    output["group_rates"]=dict(unique=1000*G["improved_groups"]/G["episodes"],executed=1000*G["improved_groups"]/timing["all"]["battles"])
    gen=Counter();statuses=Counter()
    for p in sorted((OUT/"worlds").glob("*.json.gz")):
        block=read(p);gen["worker_batch_seconds"]+=block["seconds"]
        for w in block["worlds"]:
            gen["worlds"]+=1;gen["steps"]+=w["steps"];gen["entrances"]+=len(w["entries"]);statuses[w["status"]]+=1
    output["new_world_harvest"]=dict(stats=gen,statuses=statuses)
    save_json(OUT/"metrics.json",output)
    print(G,flush=True)

if __name__=="__main__":main()
