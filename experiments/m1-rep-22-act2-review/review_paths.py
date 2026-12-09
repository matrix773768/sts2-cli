"""Identify played card instances along already verified deterministic display paths."""
from argparse import ArgumentParser
from time import perf_counter

from review_capture import observe
from review_index import read_gzip
from review_job import ROOT, open_pin, output, pin, read, save


def case_paths(exe, ref, out):
    data=read_gzip(ref)
    tape=data["run"]["tape"]
    roots={r["step"]:r for r in data["observed"]["actions"]}
    menus={q["step"]:q for q in data["search"]}
    matched=[r for r in data["candidate_paths"] if r["matched"]]
    jobs=[]
    for item in matched:
        step,i=item["step"],item["candidate"]
        path=menus[step]["options"][i]["actions"]
        jobs.append(dict(seed=data["case"]["seed"],tape=tape[:step]+path,capture=step))
    if not jobs:
        return []
    rows=observe(exe,jobs,out)
    mapped=[]
    for item,result in zip(matched,rows,strict=True):
        step,i=item["step"],item["candidate"]
        actions=result["actions"]
        assert actions[0]["before"]==roots[step]["before"]
        assert [r["action"] for r in actions]==item["proof"]["actions"]
        assert [r["native"] for r in actions]==menus[step]["options"][i]["actions"]
        # Preserve only the public hand/slots needed to resolve each verified action name.
        public=[]
        for row in actions:
            board=row["before"]["board"]
            public.append(dict(action=row["action"],native=row["native"],
                public={k:board[k] for k in ("hand","potions","potion_slots")}))
        mapped.append(dict(step=step,candidate=i,actions=public))
    return mapped


def main():
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("capture")
    args=cli.parse_args()
    begin=perf_counter()
    result=ROOT/args.capture/"result.json"
    panel=read(result)
    observer=open_pin(panel["observer"])
    paths={}
    for case in panel["cases"]:
        label=case["case"]
        paths[label]=case_paths(observer,case["raw"],output()/"tmp"/(label+".json"))
        print(label,len(paths[label]),flush=True)
    dest=output()/"paths.json.gz"
    save(dest,paths)
    save(output()/"result.json",dict(capture=pin(result),paths=pin(dest),counts={k:len(v) for k,v in paths.items()},
                                    wall_s=perf_counter()-begin))


if __name__=="__main__":
    main()
