"""Fixed-world intervention on the earliest replaceable setup card of each successful C route."""
import shutil
from demand_config import *
from native_jobs import workers,run,fight
from native_build import EXE
from evaluate import score
def main():
    output=[]
    for panel in ("historical","historical-suffix","natural","confirmation"):
        specs={s["world"]:s for s in gz(OUT/(panel+".json.gz"))}
        cases=[r for r in gz(OUT/(panel+"-C.json.gz")) if r["strict"] and r["prep_alternatives"]]
        tasks=[]
        for r in cases:
            spec=specs[r["world"]];j=spec["job"];test=r["prep_alternatives"][0]
            force=[None]*test["step"]+[test["native"]]
            job=dict(fight(spec["root"],j["pct"],j["rng"],witness=True,effect_events=True),
                     goal=r["goal"],script=j.get("script",[]),use_head=True,force=force)
            tasks.append((r,spec,job,test))
        with workers(exe=EXE,scratch=OUT) as w:
            for directory in w.dirs:shutil.copyfile(OUT/"C.json",directory/"demand.json")
            for off in range(0,len(tasks),24):
                block=tasks[off:off+24]
                for (r,spec,j,test),row in zip(block,run(w,[j for _,_,j,_ in block]),strict=True):
                    actual=row["detail"][test["step"]]
                    assert (actual["key"],actual["native"])==(test["key"],test["native"])
                    alt=score(row,spec,j,"C-intervention")
                    output.append(dict(panel=panel,world=r["world"],goal=r["goal"],test=test,original_strict=True,
                        substitute_strict=alt["strict"],original=[r["effects"]["damage"],r["effects"]["player_hit_loss"]],
                        substitute=[alt["effects"]["damage"],alt["effects"]["player_hit_loss"]],substitute_win=alt["win"]))
    zipout(OUT/"prep-interventions.json.gz",output)
if __name__=="__main__":main()
