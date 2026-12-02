"""Field accounting and controlled compact/compress/write microbenchmarks on real episodes."""
import gzip,io,json,os,tempfile,time
from collections import Counter
from statistics import median
from pathlib import Path
from settings import *
from produce import compact
from replay import expanded
clock=time.perf_counter
def dump(x):return json.dumps(x,separators=(",",":"),ensure_ascii=True).encode()
def main():
    refs=read(OUT/"d-refs.json.gz")
    sizes=Counter();timers=Counter();counts=Counter();data=[];runs=[];cards=Counter()
    for row in refs:
        p=OUT/"D/episodes"/(row["id"]+".json.gz");t=clock();raw=p.read_bytes();timers["file_read"]+=clock()-t
        t=clock();normal=gzip.decompress(raw);timers["inflate"]+=clock()-t
        t=clock();ep=json.loads(normal);timers["parse_compact"]+=clock()-t
        counts["episodes"]+=1;sizes["persisted_gzip"]+=len(raw);sizes["persisted_json"]+=len(normal)
        counts["steps"]+=len(ep["steps"]);counts["edges"]+=len(ep["boundaries"])
        resources=ep["entry"];runs.append([ep["root"],len(ep["steps"][0]["board"]["hand"]),resources["relics"],len(ep["steps"])])
        c=[];ids={}
        boards=[s["board"] for s in ep["steps"]]+[b["board"] for k,b in ep["boundaries"]]
        for board in boards:
            actual=expanded(board,ep["cards"]);calls=sum(len(board[z]) for z in ("hand","discard","exhaust","play","top","bottom","bag"))
            counts["intern_calls"]+=calls;t=clock();compact(actual,c,ids);timers["compact"]+=clock()-t
        counts["intern_unique_per_ep"]+=len(c)
        for s in ep["steps"]:
            for key,v in s.items():
                if key=="board":v=expanded(v,ep["cards"])
                sizes["field_"+key]+=len(dump(v))
        for k,b in ep["boundaries"]:sizes["boundary_json"]+=len(dump(dict(b,board=expanded(b["board"],ep["cards"]))))
        t=clock();buf=dump(ep);timers["encode_bulk"]+=clock()-t
        t=clock();compressed=gzip.compress(buf,compresslevel=4);timers["compress_bulk"]+=clock()-t;data.append(compressed)
        t=clock();buffer=io.BytesIO()
        with gzip.GzipFile(fileobj=buffer,mode="wb",compresslevel=4) as gz:
            with io.TextIOWrapper(gz,encoding="utf8") as txt:json.dump(ep,txt,separators=(",",":"),allow_nan=False)
        timers["stream_json_gzip_ram"]+=clock()-t
    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        folder=Path(folder);small=[];packed=[]
        for trial in range(3):
            order=("small","packed") if trial%2==0 else ("packed","small")
            for variant in order:
                t=clock()
                if variant=="small":
                    for i,b in enumerate(data):
                        fd,name=tempfile.mkstemp(dir=folder);os.close(fd);p=Path(name);p.write_bytes(b);p.replace(folder/f"row-{trial}-{i}")
                    small.append(clock()-t)
                else:
                    with (folder/f"pack-{trial}").open("wb") as out:
                        for b in data:out.write(b)
                    packed.append(clock()-t)
    save("storage",dict(times=timers,sizes=sizes,counts=counts,file_trials=small,shard_trials=packed,coverage=runs))
if __name__=="__main__":main()
