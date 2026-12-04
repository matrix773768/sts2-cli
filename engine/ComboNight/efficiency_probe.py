"""Balanced end-to-end CPU trial on additional engineering worlds, with original numerical inference."""
from exact_score import *
from collections import Counter

def signature(raw):
    states,menus=pack_menus(raw)
    for m in menus:
        m.pop("generation_ns",None);m.pop("inference_ns",None)
    return orjson.dumps([native.compact(raw),states,menus])

def run():
    bench_result=load(OUT/"exact-score-old.json")
    assert all(x["bit_equal"] for x in bench_result["arms"].values())
    first=SPLITS["gate"][0]+32;outer=native.scorer();results={};total=[0.,0.]
    for key in ("B","M","K"):
        pol=Policy(key);original=pol.value;fast=ExactScore(original)
        seconds=[0.,0.];blocks=[]
        for block in range(4):
            js=[full(w,infer=True,extended=True) for w in range(first+4*block,first+4*block+4)]
            hashes=[None,None];cost=[0.,0.]
            for i in ((0,1) if block%2==0 else (1,0)):
                pol.value=(original,fast)[i];beg=job_cpu()
                runs=pol.sim(js,outer=outer)
                cost[i]=job_cpu()-beg
                hashes[i]=[hashlib.sha256(signature(w)).hexdigest() for w in runs]
            assert hashes[0]==hashes[1],(key,block)
            for i in range(2):seconds[i]+=cost[i];total[i]+=cost[i]
            blocks.append(dict(first=js[0]["seed"],cpu=cost,identical_run_hashes=hashes[0]))
            print(key,block,cost,flush=True)
        results[key]=dict(cpu=seconds,ratio=seconds[1]/seconds[0],blocks=blocks)
    enabled=total[1]<total[0] and all(x["ratio"]<=1.02 for x in results.values())
    dump(OUT/"public-runtime-end-to-end.json",dict(enabled=enabled,arms=results,total_cpu=total,source_sha=sha(HERE/"exact_score.py"),
         worlds_per_arm=16,paired_full_run_comparisons=48,criterion="lower combined job CPU and no arm more than 2% slower; every actual tape, candidate, score and outcome must agree"))

if __name__=="__main__":run()
