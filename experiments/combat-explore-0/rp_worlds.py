from live import *
def run(phase):
    seq=selected(phase);assert len(seq)==len(set(seq))
    start=time.perf_counter();refs=[];splits={}
    with ProcessPoolExecutor(6,initializer=setup_e) as pool:
        for i,r in enumerate(pool.map(present,[(phase,j) for j in seq]),1):
            refs.append(r)
            if i in (1,6,16,len(seq)) or i%64==0:
                splits[i]=time.perf_counter()-start
                print(phase,i,round(splits[i],2),free(),flush=True)
    print(put(Z/phase/'worlds.json',dict(refs=refs,splits=splits,wall=time.perf_counter()-start,workers=6)),flush=True)
if __name__=='__main__':run(sys.argv[1])
