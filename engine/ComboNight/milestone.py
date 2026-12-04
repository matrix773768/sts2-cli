"""Freeze an ordered, contiguous per-world prefix so optimizer resumes see identical examples."""
from identity import *
def wait(gen,limit,name):
    c=0;entries=[];first={"g1":4281000000,"g2":4285000000}[gen];stamp=0
    while c<limit:
        p=DATA/(gen+"-index")/"train"/f"{first}.json"
        if not p.exists():
            if time.time()-stamp>90:print("waiting prefix",first,c,flush=True);stamp=time.time()
            time.sleep(3);continue
        x=read(p);entries.append(dict(first=first,fights=x["counts"]["fights"],trajectory=x["files"][0],actor=x["files"][1]));c+=x["counts"]["fights"];first+=4
    write(OUT/(name+"-inputs.json.gz"),dict(shards=entries,sorted_prefix_fights=limit,available_through_boundary=c,policy=read(OUT/(gen+"-producer.json"))["policy"]))
if __name__=="__main__":
    import subprocess
    wait(sys.argv[1],int(sys.argv[2]),sys.argv[3])
    if len(sys.argv)>4:sys.exit(subprocess.call(sys.argv[4:]))
