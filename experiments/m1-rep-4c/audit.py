from run import *

def audit(name,jobs):
    start=time.monotonic()
    dst=HERE/name
    dst.mkdir(exist_ok=True)
    def shard(i):
        subset=jobs[i::8]
        path=W/f"{name}-{i}.jsonl"
        path.write_bytes(b"".join(json.dumps(j).encode()+b"\n" for _,j in subset))
        with path.open("rb") as feed,gzip.open(dst/f"{i:02}.gz","wt",encoding="utf8") as output:
            with subprocess.Popen([W/"target/release/audit.exe",B],stdin=feed,stdout=subprocess.PIPE) as p:
                for (meta,_),line in zip(subset,p.stdout,strict=True):
                    output.write(json.dumps({**meta,**json.loads(line)},separators=(",",":"))+"\n")
                assert p.wait()==0
    with concurrent.futures.ThreadPoolExecutor(8) as ex:list(ex.map(shard,range(8)))
    save(dst/"budget.json",dict(episodes=len(jobs),workers=8,wall_s=time.monotonic()-start))

if __name__=="__main__":
    roots=read(HERE/"roots.json")["actions"]
    audit("prepared-inputs",[(dict(id=r["id"]),dict(seed=r["seed"],prefix=r["prefix"],tape=[],inputs=True)) for r in roots])
    jobs=[]
    for group in ("greedy","continuations"):
        for r in rows(group):
            if r["arm"]=="CC":
                pref=roots[r["root_id"]]["prefix"] if "root_id" in r else []
                jobs.append((dict(group=group,job=r["job"]),dict(seed=r["seed"],prefix=pref,tape=[x[0] for x in r["trace"]],inputs=False)))
    audit("correction-maps",jobs)
