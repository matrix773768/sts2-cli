"""Validate added natural roots against engine replay and build the held-out final Boss supplement."""
from rare import *
from collections import Counter
from itertools import chain

def main():
    g=bank(start("R0")["state"])
    prior=[r for key in ("3/boss3","3/boss4") for rows in g[key].values() for r in rows]
    proposed=load(OUT/"rare-training.json.gz")
    directory=WORK/"qualify";directory.mkdir(exist_ok=True)
    for name in ("capacity.bin","capacity.json"):shutil.copyfile(OUTSIDE/name,directory/name)
    w=Workers(OBS,EXP.parent,directory,6);rows_out=[]
    try:
        w.publish()
        old=set();new=set()
        for source,keep in [(prior,False),(proposed,True)]:
            for i in range(0,len(source),24):
                chunk=source[i:i+24]
                jobs=[dict(r,task="A",sample=True,record_roots=True,donor=True,prune=True,temperature=1.5,eval=True,rng=403) for r in chunk]
                rows,_=run_jobs(w,jobs)
                for r,o in zip(chunk,rows):
                    entry=o["entries"][0]
                    assert o["valid"] and entry["pos"]==0 and entry["enc"]==r["enc"] and entry["boss"]==r["boss"]
                    sig=(r["seed"],r["enc"],entry["public"])
                    if keep:
                        assert entry["public"]==r["public_signature"]
                        if sig not in old and sig not in new:rows_out.append(r);new.add(sig)
                    else:old.add(sig)
        assert len(rows_out)>0 and {r["boss"] for r in rows_out}=={3,4}
        dump(OUT/"rare-qualified.json.gz",rows_out)
        report=dict(existing_root_states=len(old),proposed=len(proposed),validated=len(rows_out),counts=Counter(r["boss"] for r in rows_out))
        save(OUT/"qualification.json",report)
        held=load(OUT/"panel.json.gz")
        upstream=[r for r in held if r["boss"]==3]
        mid=[r for r in held if r["act"]==3 and not r["boss"]]
        frozen=file_hash(OUTSIDE/"capacity.bin")
        retained={};rng=random.Random(391177)
        for wave in range(100):
            jobs=[dict(rng.choice(upstream if rng.random()<.65 else mid),task="A",sample=True,record_roots=True,donor=True,
                       prune=True,temperature=1.5,eval=True,rng=rng.getrandbits(62)) for _ in range(48)]
            rows,_=run_jobs(w,jobs)
            for j,o in zip(jobs,rows):
                if not o["valid"]:continue
                for e in o.get("entries",[]):
                    if e["pos"]==0 or e["boss"] not in (3,4):continue
                    r=online_pool.identify(dict({k:e[k] for k in ("act","floor","room","boss","enc")},seed=j["seed"],
                                                prefix=j["prefix"]+o["tape"][:e["pos"]]),frozen)
                    key=(r["seed"],e["enc"],e["public"])
                    if key in retained or sum(k[:2]==key[:2] for k in retained)>=4:continue
                    retained[key]=r
                    if e["boss"]==3:upstream.append(r)
            if sum(r["boss"]==4 for r in retained.values())>=12:break
        assert not {r["seed"] for r in retained.values()} & {r["seed"] for r in rows_out}
        dump(OUT/"panel-rare.json.gz",list(retained.values()))
        report.update(confirm_donor_waves=wave+1,confirm_counts=Counter(r["boss"] for r in retained.values()))
        save(OUT/"qualification.json",report)
    finally:w.close()
if __name__=="__main__":main()
