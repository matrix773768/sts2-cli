"""Additional frozen sampled full-health trials on every preregistered late panel root."""
from evaluate import job, load, pool, run, save

def main():
    ids=set(load("panel.json.gz"))
    jobs=[]
    for r in load("roots.json.gz"):
        if r["boss"]>1 and r["id"] in ids:
            for repeat in range(1,8):
                j=job(r,100,True)
                j["rng"]+=repeat*(2**32)
                jobs.append(j)
    with pool("latest",label="-repeats") as w:rows=run(w,jobs)
    for j,r in zip(jobs,rows):
        assert j["rng"]==r["rng"] and j["seed"]==r["seed"]
        r.update(id=j["id"],stage=j["boss"],enc=j["enc"],pct=100,sample=True)
    save("repeats.json.gz",rows)
if __name__=="__main__":main()
