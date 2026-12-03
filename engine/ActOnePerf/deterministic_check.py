"""Isolate algorithm differences from variation in repeated historical CUDA runs."""
import os
os.environ["CUBLAS_WORKSPACE_CONFIG"]=":4096:8"
from backends import backend,measure
from variants import probe,equivalent
from bench import *
def main():
    torch.use_deterministic_algorithms(True)
    path=assets.verify(source());pool=load_training(196608);panel=historical_panel()
    assert len(pool)==229345
    timing=read(OUT/"backends.json");modes=read(OUT/"input-cost.json")
    fastest_kernel=min({r["backend"] for r in timing},key=lambda k:np.median([r["total_s"] for r in timing if r["backend"]==k]))
    fastest_input=min([read(OUT/"baseline.json"),*modes],key=lambda r:r["total_s"])["mode"]
    reference=probe(pool,path,"baseline");results={}
    for mode,kernel in dict.fromkeys([("baseline","original"),(fastest_input,"original"),("baseline",fastest_kernel),(fastest_input,fastest_kernel)]):
        with backend(kernel):
            result=probe(pool,path,mode);d=equivalent(reference,result)
            d["resume"]=equivalent(result,probe(pool,path,mode,True))
        results[mode+"/"+kernel]=d
        emit("deterministic-equivalence",results)
    rows=[]
    for j,(mode,kernel) in enumerate([("baseline","original"),(fastest_input,fastest_kernel),(fastest_input,fastest_kernel),("baseline","original")]):
        if time.time()>DEADLINE-125:break
        rows.append(measure(pool,panel,path,mode,kernel,f"controlled-{j}"));emit("controlled-timing",rows)
    if time.time()<DEADLINE-100:
        from kernel_trace import capture
        capture(pool,path)
if __name__=="__main__":main()
