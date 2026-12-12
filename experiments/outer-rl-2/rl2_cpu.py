"""Report machine-wide activity by efficiency class from the original job samples."""
from collections import defaultdict
from hashlib import sha256
import orjson
from rl2_env import ONE,HERE,read,open_pin


def summarize(ref):
    job=read(open_pin(ref))
    samples=job["samples"]
    if len(samples)<2:
        return
    classes=defaultdict(list)
    for group,cpu,kind,_ in samples[0]["cpu_set_flags"]:
        assert group==0
        classes[str(kind)].append(cpu)
    assert classes=={"1":list(range(8)),"0":list(range(8,16))}
    for s in samples:
        assert len(s["per_cpu"])==16
        assert all(group==0 and cpu in classes[str(kind)] for group,cpu,kind,_ in s["cpu_set_flags"])
    first,last=samples[0],samples[-1]
    duration=last["epoch"]-first["epoch"]
    # Windows kernel times include idle. Use per-processor cumulative deltas.
    busy=[]
    for a,b in zip(first["per_cpu"],last["per_cpu"],strict=True):
        idle,kernel,user=[b[i]-a[i] for i in range(3)]
        busy.append(1-idle/(kernel+user))
    system=1-(last["system_cpu"][0]-first["system_cpu"][0])/(last["system_cpu"][1]-first["system_cpu"][1])
    assert abs(sum(busy)/16-system)<.015,(ref,system,busy)
    return dict(timing=ref,start=first["epoch"],sample_seconds=duration,n=len(samples),exit=job["exit"],
        all_ac=all(s["power"]["ac"]==1 for s in samples),
        job_cpu_per_s=job["cpu"]/(job["stop"]-job["start"]),system_busy=system,by_cpu=busy,
        class_mean={k:sum(busy[i] for i in v)/len(v) for k,v in classes.items()})


def main():
    comparisons=read(HERE/"speed-history.json")
    data={}
    for k,folder in (("rl1",ONE),("rl2",HERE)):
        index=folder/"external-index.json.gz"
        assert sha256(index.read_bytes()).hexdigest()==read(folder/"archive.json")["index_sha256"]
        refs=[x for x in read(index) if "/panels/" in x["path"] and "/jobs/" in x["path"] and x["path"].endswith(".json")]
        data[k]=sorted([s for r in refs if (s:=summarize(r))],key=lambda s:s["start"])
    matched={}
    for tag,row in comparisons.items():
        record,=[x for x in data["rl1" if tag=="previous" else "rl2"] if x["timing"]==row["timing"]]
        assert abs(record["job_cpu_per_s"]-row["cpu_occupancy"])<1e-8
        matched[tag]=record["class_mean"]
    report=dict(cpu_ids={"1":list(range(8)),"0":list(range(8,16))},matched=matched,runs=data)
    (HERE/"speed-cpu.json").write_bytes(orjson.dumps(report,option=orjson.OPT_SORT_KEYS)+b"\n")
    print(matched)


if __name__=="__main__":
    main()
