"""Incremental canonical feature encoding and lossless memory packing."""
import concurrent.futures as ft
import time
from settings import *
import cache
from compact import compact_file,COMPACT

def work(pair):
    path,old=pair
    if old:p=path
    else:
        cache.CACHE=CACHE
        cache.encode(path)
        p=CACHE/(path.stem+".pkl")
    compact_file(p)
if __name__=="__main__":
    old=sorted(OLD_CACHE.glob("*.pkl"))+sorted(B_CACHE.glob("*.pkl"))
    with ft.ProcessPoolExecutor(4) as pool:
        while time.time()<END-1100:
            chosen=OUT/"scale-point.json"
            count=read(chosen)["increment"] if chosen.exists() else 196608
            raw=[p for p in (DATA/"natural").glob("*.json.gz") if int(p.name.split(".")[0])<START+count]
            done={p.name for p in COMPACT.glob("*.pkl")}
            batch=[(p,False) for p in sorted(raw) if p.stem+".pkl" not in done]
            batch += [(p,True) for p in old if p.name not in done]
            for _ in pool.map(work,batch[:192],chunksize=4):pass
            if not batch:
                if len(raw)==count//16:break
                time.sleep(3)
            print(len(done),len(raw),time.time(),flush=True)
