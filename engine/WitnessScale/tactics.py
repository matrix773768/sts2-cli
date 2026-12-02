"""Native autonomous continuations from the same 600 archived validation starts."""
import time
from scale_config import *
from autonomous import observed
from native_jobs import workers,run,PACKED_EXE
from cache_inputs import preparation


def inspect(ep,begin,end,spec):
    actual=ep["steps"][begin:end]
    prefix=0
    for step,move in zip(actual,spec["moves"]):
        if [step["key"],step["native"]]!=list(move):break
        prefix+=1
    actual_prep=[j for j in range(begin,end) if preparation(ep,j,end)]
    wanted=spec["prep_labels"]
    observed_keys={s["key"]:s["native"] for s in actual}
    return dict(prefix=prefix,target_length=len(spec["moves"]),actual_prep_steps=len(actual_prep),
                wanted_prep=len(wanted),reached_prep=sum(k in observed_keys for k,_ in wanted),
                matched_prep=sum(observed_keys.get(k)==a for k,a in wanted))


def evaluate(tag):
    dest=RUN/(tag+"-free.json.gz")
    if dest.exists():return
    specs=gz(old_ref(OLD/"autonomy-spec.json.gz"))
    routes=gz(old_ref(OLD_CACHE/"validation-routes.json.gz"))
    labels=gz(old_ref(OLD_CACHE/"validation-labels.json.gz"))
    expected={routes[l["route"]]["signature"]:[(s["key"],s["native"]) for s in l["steps"] if s["prep"]] for l in labels}
    for s in specs:s["prep_labels"]=expected[s["route"]["signature"]]
    source=weight(tag);native=assets.sha(PACKED_EXE);out=[];tick=time.perf_counter()
    with workers(assets.verify(source).parent,exe=PACKED_EXE,scratch=RUN) as w:
        for off in range(0,len(specs),16):
            batch=specs[off:off+16]
            for row,s in zip(run(w,[q["job"] for q in batch]),batch,strict=True):
                out.append(observed(row,s,tag,native,source["sha256"],inspect))
    if tag in ("A","old-5"):
        old=gz(old_ref(OLD/(("A" if tag=="A" else "B")+"-autonomous.json.gz")))
        assert all(all(n[k]==v for k,v in a.items()) for n,a in zip(out,old,strict=True))
    zipout(dest,out)
    print(tag,len(out),time.perf_counter()-tick,flush=True)


if __name__=="__main__":
    for tag in sys.argv[1:]:evaluate(tag)
