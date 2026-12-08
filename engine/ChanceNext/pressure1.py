"""Repeat the documented B40 terminal-delay witness as a separate pressure test."""
from paths1 import OUT, RAW, REPO, open_pin, pin, read, save, sha
from live_runtime import LiveLane

def main():
    loop=REPO/"experiments/m1-rep-14-loop-2-large/failure-witness.json"
    meta=read(loop)["cases"][0]
    historic=read(open_pin(meta["record"]))
    entry=historic["entry"]
    k=read(OUT/"combination-lock.json")["k"]
    run=LiveLane()
    try:
        arms={}
        for name,config in (("J0",{}),("B0",dict(model="B40")),("B1",dict(model="B40",k=k))):
            evidence=run.fight(entry,name,**config)
            assert evidence["verified"],name
            dest=RAW/"pressure"/f"{name}.json.gz"
            save(dest,evidence)
            arms[name]={p:evidence[p] for p in ("status","hp","steps","delay_count","longest_delay","verified","overrides")}
            arms[name]["trace"]=pin(dest)
            print("terminal pressure",name,arms[name]["longest_delay"],arms[name]["hp"],flush=True)
    finally:
        run.close()
    save(OUT/"terminal-pressure.json",dict(source=sha(loop),historical=meta["record"],world=entry["job"]["seed"],
           scope="previous Ordinary stress case; not a B40 room-routing trial",arms=arms))
if __name__=="__main__":
    main()
