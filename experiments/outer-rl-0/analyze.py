"""Publish capability tables by immutable panel and by paired initial seed."""
from argparse import ArgumentParser
import gzip
from os import getpid, replace
import orjson
from rl_backend import JOB, read, pin
from rl_metrics import panel, paired, summarize


def json_bytes(value):
    return orjson.dumps(value,option=orjson.OPT_SERIALIZE_NUMPY|orjson.OPT_SORT_KEYS)


def write(path,value):
    raw=json_bytes(value)
    temp=path.with_name(f"{path.name}.{getpid()}.writing")
    temp.write_bytes(gzip.compress(raw,compresslevel=1,mtime=0) if path.suffix==".gz" else raw)
    replace(temp,path)


def extract(name):
    root=JOB/"analysis"
    root.mkdir(exist_ok=True)
    index=root/(name+".json")
    result=pin(JOB/"panels"/name/"result.json")
    if index.exists():
        old=read(index)
        assert old["source"]==result and pin(root/(name+".gz"))==old["summaries"]
        return orjson.loads(gzip.decompress((root/(name+".gz")).read_bytes())),old["capability"]
    rows=panel(name)
    stats=summarize(rows)
    builds={}
    for status in ("Death","Boss2Clear"):
        family=[r for r in rows if r["status"]==status]
        if family:
            r=sorted(family,key=lambda v:(v["metrics"]["deck"],v["seed"]))[len(family)//2]
            builds[status]=dict(seed=r["seed"],deck=r["deck"],relics=r["relics"],death=r["death"])
    stats["median_size_examples"]=builds
    write(root/(name+".gz"),rows)
    write(index,dict(source=result,capability=stats,summaries=pin(root/(name+".gz"))))
    return rows,stats


def compare(left,right):
    a,_=extract(left)
    b,_=extract(right)
    facts=paired(a,b)
    write(JOB/"analysis"/(right+"-vs-"+left+".json"),facts)
    return facts


if __name__=="__main__":
    cli=ArgumentParser()
    cli.add_argument("left")
    cli.add_argument("right",nargs="?")
    args=cli.parse_args()
    if args.right:
        compare(args.left,args.right)
    else:
        extract(args.left)
