"""Cross-check each newly measured D/F pair with the optimized collection."""
import json
from archive import Archive
from common import read
from pipeline import OUT
from verify import same_index


def main():
    receipts=[]
    for i in range(1,4):
        baseline=OUT/f"quiet-base{i}"
        path=OUT/f"quiet-p1-{i}"
        arc=Archive(path)
        for mode in ("D","F"):
            directory=baseline/mode
            for eid in arc.index["episodes"]:
                item=arc.get(eid)
                for folder,key in (("episodes","episode"),("events","events")):
                    prior=read(directory/folder/(eid+".json.gz"))
                    actual=dict(item[key])
                    prior.pop("native")
                    actual.pop("native")
                    if actual!=prior:raise ValueError((i,mode,eid,key))
            tables=same_index(path/"index.sqlite",directory/"index-144-plain.sqlite")
            receipts.append(dict(trial=i,mode=mode,tables=tables,episodes=len(arc.index["episodes"])))
    (OUT/"crosscheck.json").write_text(json.dumps(receipts,indent=2))
    print("D/F/P1 matched in all three repetitions")


if __name__=="__main__":
    main()
