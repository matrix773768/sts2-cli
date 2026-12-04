"""Independent progress checks for long confirmation workers, including native replay and analysis."""
from identity import *

def watch():
    seal=read(OUT/"final-seal.json");queue=LOG/"queue-quiet"
    paths={
        "q-formal-runs":[LOG/"final-runs"/k for k in seal["run"]],
        "q-formal-battles":[DATA/"greedy"/seal["battle_split"],LOG/"final-battle-actual",
                            *[LOG/"final-battle"/k for k in seal["battle"]]],
    }
    maximum={k:0 for k in paths};samples=0
    while time.time()<END-15:
        unfinished=[k for k in paths if not (queue/(k+".done")).exists()]
        if not unfinished:break
        now=time.time();ages={}
        for k in unfinished:
            stamps=[p.stat().st_mtime for p in [*paths[k],LOG/(k+".log")] if p.exists()]
            stamp=max([seal["epoch"],*stamps]);age=max(0,now-stamp);ages[k]=round(age)
            maximum[k]=max(maximum[k],ages[k])
            if age>1200:
                event=dict(tag=k,epoch=now,seconds_without_output=age,last_progress=stamp,
                           root=read(queue/(k+".active")),resources=read(LOG/"quiet-sensors.json"))
                write(LOG/("witness-confirmation-stall-"+k+".json"),event)
                raise RuntimeError((k,"20 minutes without a committed block or progress log",stamp))
        samples+=1
        if samples%5==1:
            print(datetime.now().isoformat(timespec="seconds"),ages,flush=True)
        time.sleep(45)
    write(OUT/"formal-progress-watch.json",dict(samples=samples,max_observed_output_age_s=maximum,
          interval_s=45,stall_threshold_s=1200,final_receipts={k:read(queue/(k+".done"))["exit"] for k in paths if (queue/(k+".done")).exists()}))

if __name__=="__main__":watch()
