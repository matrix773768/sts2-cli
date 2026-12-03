"""Interleave contiguous natural shards across processes; order admits a complete midpoint."""
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
import sys,time
from settings import START, DATA, OUT, END, native, bind, read
def main(lane,lanes):
    bind()
    shard=16
    with ThreadPoolExecutor(3) as pool:
        active={}
        todo=iter(range(START+lane*shard,START+196608,shard*lanes))
        while True:
            while len(active)<3 and time.time()<END-1200:
                start=next(todo,None)
                if start is None:break
                choice=OUT/"scale-point.json"
                if choice.exists() and start>=START+read(choice)["increment"]:break
                if (DATA/"natural"/f"{start}.json.gz").exists():continue
                active[pool.submit(native.produce,"natural",start,shard,None,0)]=start
            if not active:break
            done,_=wait(active,return_when=FIRST_COMPLETED)
            for f in done:
                s=active.pop(f);f.result();print(s,time.time(),flush=True)
if __name__=="__main__": main(*map(int,sys.argv[1:]))
