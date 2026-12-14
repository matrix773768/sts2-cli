"""Hash and bind closed, individually durable games before the final archive."""
from resume_job import *
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from time import sleep
import gzip,orjson


def check(args):
    folder,seed,spec=args
    path=folder/f"{seed}.receipt.json"
    data=path.read_bytes()
    item=orjson.loads(data)
    assert item["seed"]==seed and item["spec"]==spec
    raw=folder/f"{seed}.json.gz"
    ref=item["file"]
    assert ref["path"]==raw.relative_to(ASSET).as_posix()
    blob=raw.read_bytes()
    assert len(blob)==ref["bytes"] and sha256(blob).hexdigest()==ref["sha256"]
    receipt=dict(path=path.relative_to(ASSET).as_posix(),sha256=sha256(data).hexdigest(),bytes=len(data))
    return [[ref,raw.stat().st_mtime_ns],[receipt,path.stat().st_mtime_ns]],item


def bind(folder):
    name=folder.name
    out=JOB/f"binding/{name}.json.gz"
    if out.exists():
        return
    result=read(folder/"result.json")
    plan=read(open_pin(result["plan"]))
    spec=plan["spec"]
    assert spec["name"]==name and len(plan["seeds"])==len(set(plan["seeds"]))==result["families"]
    if spec["model"]:
        open_pin(spec["model"])
    counts=Counter()
    files=[]
    full=effective=size=0
    digest=sha256()
    with ThreadPoolExecutor(3) as pool:
        for refs,r in pool.map(check,((folder,s,spec) for s in plan["seeds"])):
            files.extend(refs)
            digest.update(bytes.fromhex(r["file"]["sha256"]))
            counts.update(r["status"])
            full+=r["full"]
            effective+=r["effective"]
            size+=r["file"]["bytes"]
    assert (full,effective,size,counts)==(result["full"],result["effective"],result["bytes"],result["status"])
    save(out,dict(name=name,files=files,experience=digest.hexdigest(),plan=result["plan"]))
    print("bound",name,full,flush=True)


def sweep():
    for f in sorted((JOB/"panels").glob("*/result.json")):
        bind(f.parent)


if __name__=="__main__":
    with exclusive("catalog"):
        while True:
            sweep()
            if "once" in sys.argv or (JOB/"monitor.done").exists() or left()<590:
                break
            sleep(75)
