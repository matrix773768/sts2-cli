"""Index original training artifacts. Include the interrupted collection only in attempted work."""
from collections import Counter
from common import *
from metrics import measures

def main():
    a=read(HERE/"training-audit.json"); s=a["all"]; f=a["failed"]
    names=[p for p in RUN.iterdir() if p.is_file() and p.suffix!=".pt"]
    names.extend(p for w in sorted(RUN.glob("worker-*")) for p in w.iterdir() if p.is_file())
    gz(HERE/"production-manifest.json.gz",{p.relative_to(RUN).as_posix():dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(names)})
    assert sha(RUN/"capacity.bin")==read(HERE/"selection-lock.json")["models"]["latest"]["weights"]
    statuses={t:Counter(s["statuses"][t])+Counter(f["statuses"][t]) for t in "ABC"}
    exact=measures(f["A"])
    counts={k:list(v) for k,v in s["natural_A_bounds"].items()}
    for k,pair in counts.items():
        idx=int(k[-1])-1
        x=(exact["seen"] if k.startswith("seen") else exact["passed"] if k.startswith("pass") else exact["reach"])[idx]
        counts[k]=[n+x for n in pair]
    runs=sum(statuses["A"].values()); rates={k:[n/runs for n in v] for k,v in counts.items()}
    cond={}
    for i in range(1,5):
        lo,hi=counts[f"pass{i}"]; lseen,hseen=counts[f"seen{i}"]
        cond[i]=[lo/hseen if hseen else None,min(1.,hi/lseen) if lseen else (min(1.,hi) if hseen else None)]
    checked=read(HERE/"checkpoints.json");end=read(RUN/"run-ended.json")
    steps=sum(x["world_steps"] for mode in read(HERE/"confirmation.json")["summaries"].values() for x in mode.values())
    rs=read(RUN/"restore-48.json")
    assert rs["cpu_rng_equal"] and rs["cuda_rng_equal"] and rs["seed"]==a["seed_range"][0]
    assert a["seed_range"][1]+f["attempts"]["A"]-a["seed_range"][0]==runs
    save(HERE/"attempted.json",dict(statuses=statuses,attempts={t:sum(v.values()) for t,v in statuses.items()},
        executed=s["counts"]["executed"]+f["executed"],eligible={t:s["counts"]["eligible_"+t]+f["eligible"][t] for t in "ABC"},
        admitted_to_PPO=s["counts"]["selected"],natural_A_count_bounds=counts,natural_A_rate_bounds=rates,
        natural_A_conditional_bounds=cond,natural_A_attempts=runs,uncommitted_A=exact,formal_actions=steps,
        supervisor=end,launch=read(RUN/"launch.json"),restore=rs,seed_end_exclusive=a["seed_range"][1]+f["attempts"]["A"],
        unique_file_hashes=len({v["sha256"] for v in checked.values()})))
if __name__=="__main__":main()
