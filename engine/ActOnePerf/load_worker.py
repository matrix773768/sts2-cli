"""Replay old natural worlds or re-encode existing raw shards in a private namespace."""
from concurrent.futures import ThreadPoolExecutor,wait,FIRST_COMPLETED
from pathlib import Path
import sys,time,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"ActOneNatural"))
import settings as frozen
import cache,compact
def main(folder,kind,lane,lanes,threads):
    folder=Path(folder);kind_folder=folder/kind
    kind_folder.mkdir(parents=True,exist_ok=True)
    frozen.bind()
    scratch=folder/"scratch";scratch.mkdir(exist_ok=True)
    frozen.native.LOG=scratch;frozen.native.DATA=folder/"replay"
    cache.CACHE=folder/"canonical";compact.COMPACT=folder/"packed";compact.COMPACT.mkdir(exist_ok=True)
    def work(w):
        start=time.time()
        if kind=="native":frozen.native.produce("natural",w,16,None,0)
        else:
            p=frozen.DATA/"natural"/f"{w}.json.gz"
            cache.encode(p);compact.compact_file(cache.CACHE/(p.stem+".pkl"))
        return [w,start,time.time()]
    (kind_folder/f"{lane}.ready").touch()
    while not (folder/"start").exists() and not (folder/"stop").exists():time.sleep(.05)
    with ThreadPoolExecutor(threads) as pool,(kind_folder/f"{lane}.jsonl").open("w") as log:
        todo=iter(range(frozen.START+lane*16,frozen.START+196608,16*lanes));active=set()
        while True:
            while len(active)<threads and not (folder/"stop").exists():
                w=next(todo,None)
                if w is None:break
                active.add(pool.submit(work,w))
            if not active:break
            done,active=wait(active,return_when=FIRST_COMPLETED)
            for f in done:log.write(json.dumps(f.result())+"\n");log.flush()
if __name__=="__main__":main(sys.argv[1],sys.argv[2],*map(int,sys.argv[3:]))
