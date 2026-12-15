"""Reconstruct a quarantined query from historical, immutable branch choices."""
from rp_readback import *
from rp_run import feedback


def execute(name,seed,arm,tag):
    home=JOB/"panels"/name
    cfg=read(JOB/"plans"/(name+".json"))
    h=home/arm/str(seed)
    folder=JOB/"reproduction"/tag
    archive=Archive(seed,arm,cfg["version"],cfg["stream"])
    for f in sorted(h.glob("*.receipt.json")):
        d=read(f)
        body=decode(d["file"])
        replay_choices(archive,d,body["record"]["world"],body)
    i=len(archive.tapes)
    choice=archive.choose()
    rollout=Rollout(archive,choice,i)
    lab=ReplayLab(cfg["version"],folder/"runtime")
    try:
        r=lab.play(seed,rollout,rollout.prefix,rollout.oracle)
        w=r["world"]
        row=archive.profile_row(w,rollout.cut,i,True)
        put(folder/"case.json.gz",dict(idx=i,selected=choice,row=row,record=r))
        print(i,row["ov_pre"]["floor"],row["ov_pre"]["max"],row["ov_pre"]["relics"],flush=True)
        profile,assays=feedback(lab,seed,w,row,cfg["draws"],i)
        put(folder/"passed.json.gz",dict(profile=profile,query=assays))
    finally:
        lab.close()


if __name__=="__main__":
    execute(sys.argv[1],int(sys.argv[2]),sys.argv[3],sys.argv[4])
