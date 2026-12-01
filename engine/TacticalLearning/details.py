"""Preserve route lengths and the original genuine-combination denominator for evaluation."""
import gzip,json
from library import *
def main():
    m=read(OUT/"library.json")
    def source():
        for r in assets.rows(read(LEGACY)):yield r["id"],r["menu"],r["labels"]["128"],r["edges"]
        with assets.verify(m["trees"]).open() as f:
            for line in f:
                r=json.loads(line);yield r["job"]["id"],r["menu"],reduce_tree(r,128)[0],r["edges"]
    path=LIB/"witness-depths.jsonl.gz"
    with gzip.open(path,"xt") as stream:
        for rid,menu,rows,edges in source():
            data=[]
            for x,action in zip(rows,menu):
                vals=reduce_row(x,action)
                data.append([x["choice"],any(l["combo"] for l in x["levels"].values()),[0 if v is None else len(edges[v[2]][0]) for v in vals]])
            stream.write(json.dumps([rid,data],separators=(",",":"))+"\n")
    (OUT/"witness.json").write_text(json.dumps(assets.entry(path)))
if __name__=="__main__":main()
