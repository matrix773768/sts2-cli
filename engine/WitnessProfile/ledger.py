"""Freeze the measured panel, scalar ledger and external diagnostic payload identities."""
from settings import *
def main():
    target=REPO/"experiments/m1-rep-9b1-p0";target.mkdir(parents=True,exist_ok=True)
    records={p.stem:json.loads(p.read_bytes()) for p in sorted(OUT.glob("*.json"))}
    assert records["verified"]["matched_battles"]==288 and len(records["checks"]["strata"])==9
    for n in (1,4,8):
        for mode in "ABC":assert records[f"repeat-{mode}{n}"]["times"]["decisions"]==7112
    files=[p for p in OUT.rglob("*") if p.is_file() and "scratch" not in p.parts and p.name!="payload.json.gz"]
    write(OUT/"payload.json.gz",[assets.entry(p) for p in sorted(files)])
    info=dict(base="a0d23852dbc6504b1fdbc8d24f7c040dafbae20f",panel=assets.entry(OUT/"panel.json.gz"),
              files=assets.entry(OUT/"payload.json.gz"),profile_exe=assets.entry(EXE),production=assets.entry(EVENT_EXE),latest=common.INDEX["models"]["latest"],
              output=OUT.relative_to(assets.ROOT).as_posix(),units="perf_counter seconds; native [calls, ns, allocations, allocated bytes]; Windows process I/O bytes",
              stages=["init","prefix step","combat step","observe","legal menu","apply physical rules","encode","prepare/filter/preview","graph+forward","key menu format","key serialization","FNV+hex","detail Value","boundary projection","event drain","bind","output Value","pretty JSON","write"],records=records)
    (target/"ledger.json").write_text(json.dumps(info,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf8")
if __name__=="__main__":main()
