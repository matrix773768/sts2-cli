"""One frozen Latest sampled H0 replay per retained night Boss root, including zero-exposure roots."""
from evaluate import job, load, pool, run, save

def main():
    roots=load("roots.json.gz")
    output=[]
    with pool("latest",label="-census") as w:
        for i in range(0,len(roots),96):
            batch=roots[i:i+96]
            for j,r in zip(batch,run(w,[job(j,sample=True) for j in batch])):
                assert j["seed"]==r["seed"] and j["seed"]==r["rng"]
                r.update(id=j["id"],stage=j["boss"],enc=j["enc"])
                output.append(r)
    save("natural.json.gz",output)
if __name__=="__main__":main()
