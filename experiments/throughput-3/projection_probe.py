"""Measure allocation proxy and canonical equivalence on historical fixed FULL proofs."""
from argparse import ArgumentParser
from collections import Counter
from statistics import median
from time import thread_time_ns
import tracemalloc

from recovery import ROOT, verify_file, p, save
from host_pipeline import _legacy_project, load_projector, project_python
from bench import CORE


def containers(value):
    if type(value) is dict:
        return 1+sum(map(containers,value.values()))
    if type(value) is list:
        return 1+sum(map(containers,value))
    return 0


def benchmark(folder):
    native=load_projector(ROOT/"projector-v3/artifact.json")
    methods=(_legacy_project,project_python,native.project)
    scalars={"unicode":{"瞬时_ns":31,"秒":-0.0,"计时_s":42},
             "ordered":[False,0,True,1,None,0.0,-0.0,{"seconds":3,"seconds kept":3}],
             "native_profile":[],"timing":{},"us":11,"_us":12,"汉字seconds":42}
    assert len({p.orjson.dumps(method(scalars),option=p.orjson.OPT_SORT_KEYS) for method in methods})==1
    malformed=[]
    malformed.append(malformed)
    for bad,error in ((malformed,RecursionError),({7:1},TypeError)):
        try:
            native.project(bad)
        except error:
            pass
        else:
            raise AssertionError(f"projector accepted malformed {type(bad).__name__}")
    counts=Counter()
    cpu=Counter()
    memory={method.__name__:[] for method in methods}
    proofs=sorted(folder.glob("p00-*.json.gz"))
    for index,path in enumerate(proofs):
        row,_=verify_file(path)
        root={k:row["proof"][k] for k in CORE}
        expected=None
        for j in range(len(methods)):
            method=methods[(index+j)%len(methods)]
            began=thread_time_ns()
            out=method(root)
            cpu[method.__name__]+=thread_time_ns()-began
            raw=p.orjson.dumps(out,option=p.orjson.OPT_SORT_KEYS)
            if expected is None:
                expected=raw
            else:
                assert raw==expected,path
            del out
            if index%6==0:
                tracemalloc.start(1)
                try:
                    out=method(root)
                    memory[method.__name__].append(tracemalloc.get_traced_memory()[1])
                    del out
                finally:
                    tracemalloc.stop()
        result,walked,edges,copies=native.counts(root)
        assert p.orjson.dumps(result,option=p.orjson.OPT_SORT_KEYS)==expected
        counts.update(containers_walked=walked,edges_walked=edges,new_old=containers(_legacy_project(root)),new_native=copies)
    return dict(cases=len(proofs),synthetic=["canonical scalar types and unicode","cyclic input","non-string keys"],
                counts=dict(counts),probe_cpu_ns=dict(cpu),memory_samples=len(next(iter(memory.values()))),
                peak_temporary_traced_bytes_median={k:median(v) for k,v in memory.items()})


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("name")
    cli.add_argument("job",default="fixed-a-first",nargs="?")
    args=cli.parse_args()
    for name in (args.name,args.job):
        assert name.isascii() and name.replace("-", "").isalnum()
    result=benchmark(ROOT/args.job)
    save(ROOT/(args.name+".json"),result)
    print(result,flush=True)
