"""Check evaluation instrumentation before locking, using development worlds exclusively."""
from evaluate import *
def main():
    folder=WORK/"observer-proof"
    db,h,_,_,_=learner("R3",start("R3"));publish(db,h,folder)
    jobs=[dict(task="A",sample=bool(i%2),rng=s,seed=s,prune=True,temperature=1.5,eval=True,local=True,upgrade=True) for i,s in enumerate(range(84700000,84700016))]
    outputs=[]
    for exe in (EXE,OBS):
        w=Workers(exe,EXP.parent,folder,2)
        try:
            w.publish();rows,_=run_jobs(w,jobs);outputs.append(rows)
        finally:w.close()
    for a,b in zip(*outputs):
        assert all(a[k]==b[k] for k in ("status","actions_hash","boss","pass","steps","act","floor"))
        assert len(b["fights"]) and all(f[3]>0 and (f[4]==0 or f[5]) for f in b["fights"])
    save(OUT/"observer-test.json",dict(worlds=len(jobs),fights=sum(len(r["fights"]) for r in outputs[1]),exact=True,
        worker=file_hash(EXE),observer=file_hash(OBS)))
if __name__=="__main__":main()
