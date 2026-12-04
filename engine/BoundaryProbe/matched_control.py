"""Optional higher raw-search budget, chosen solely by development cost, on a fixed world prefix."""
from panels import *
from statistics import mean
from statistics_value import clustered
def measure(seal):
    cfg=seal["near_cost"];arm="raw"+str(cfg["limit"])
    batch=roots("battle",cfg["worlds"]);sc=value()
    pool_jobs=[batch[i:i+8] for i in range(0,len(batch),8)]
    with ThreadPoolExecutor(2) as workers:list(workers.map(lambda p:battle_block("near-cost",arm,p[1],p[0],sc),enumerate(pool_jobs)))
    first,last=SPLITS["battle"][0],SPLITS["battle"][0]+cfg["worlds"]
    summary={};table={}
    for stage,k in [("formal-battle","A"),("formal-battle","B"),("formal-battle","H"),("near-cost",arm)]:
        tally=Counter();rr={};sec=0
        for file in sorted((LOG/stage/k).glob("*.json.gz")):
            chunk=load(file)
            keep=[r for r in chunk["rows"] if first<=r["world"]<last]
            sec+=chunk["seconds"]*len(keep)/len(chunk["rows"])
            for r in keep:
                rr[(r["world"],r["entry_step"])]=r;tally.update(r["cost"])
        table[k]=rr;summary[k]=dict(hp=mean(r["hp"] for r in rr.values()),deaths=sum(not r["win"] for r in rr.values()),steps=tally["search_steps"],simulation_worker_s=sec)
    keys=sorted(table["B"])
    assert all(sorted(r)==keys for r in table.values())
    def diff(field):return clustered([x[0] for x in keys],[table[arm][x][field]-table["B"][x][field] for x in keys])
    write(OUT/"near-cost-control.json",dict(config=cfg,pairs=len(keys),arms=summary,delta_HP=diff("hp"),delta_win=diff("win"),cost_ratio=summary[arm]["simulation_worker_s"]/summary["B"]["simulation_worker_s"],
        accounting="Common 16-world prefix; boundary block worker time is pro-rated by fight count if a shard straddles the cutoff. Native replay excluded from the cost fit, separately archived."))

