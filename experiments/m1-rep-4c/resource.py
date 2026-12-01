from run import *
from collections import defaultdict
LEDGER=W/"target/release/ledger.exe"
def ledger(name,jobs,workers=8):
    dst=HERE/name;dst.mkdir(exist_ok=True)
    start=time.monotonic()
    def shard(i):
        subset=jobs[i::workers]
        inp=W/f"{name}-{i}.jsonl"
        inp.write_bytes(b"".join(json.dumps(j).encode()+b"\n" for j in subset))
        with inp.open("rb") as f,gzip.open(dst/f"{i:02}.gz","wt",encoding="utf8",compresslevel=5) as out:
            with subprocess.Popen([LEDGER],stdin=f,stdout=subprocess.PIPE) as proc:
                for j,line in zip(subset,proc.stdout,strict=True):
                    r=json.loads(line)
                    assert r["seed"]==j["seed"]
                    if "floor" in j:assert r["floor"]==j["floor"]
                    for k in ("arm","id","action","group"):
                        if k in j:r[k]=j[k]
                    out.write(json.dumps(r,separators=(",",":"))+"\n")
                assert proc.wait()==0
    with concurrent.futures.ThreadPoolExecutor(workers) as ex:list(ex.map(shard,range(workers)))
    save(dst/"budget.json",dict(episodes=len(jobs),wall_s=time.monotonic()-start,workers=workers))
if __name__=="__main__":
    roots=read(HERE/"roots.json")["actions"]
    ledger("mechanism-transitions",[dict(seed=r["seed"],prefix=r["prefix"],tape=[action],detail=True,id=r["id"],action=action) for r in roots for action in r["ids"]])
    jobs=[]
    for g in ("greedy","stochastic"):
        for r in rows(g):jobs.append(dict(seed=r["seed"],tape=[x[0] for x in r["trace"]],arm=r["arm"],floor=r["floor"],group=g))
    ledger("resources",jobs)
