from machine2 import *
from dp import layer
from roots1 import IndependentTransition
def main():
    lab=Probe('g3');w=Solver('w','wl');log=[]
    try:
        for a,cell,t in [(0,0,8),(4,1,10)]:
            q=IndependentTransition()
            try:exact=layer(q,0,a,t,mode=2)
            finally:q.close()
            assert exact['v']==read(M/f'exact/{a}.json')['run']['v']
            f,=lab(**req(domain('dev')[0],0,cell));g=Game(f)
            start=clock2(w)
            wide=w.solve(g,g.start,t,mode=0,limit=22000000,cap=600000,opening=1)
            entry=dict(ref=exact,cell=cell,answer=wide,peak=meter(w.p)[1],**cost2(start,clock2(w)))
            if 'act'in wide:
                assert wide['lo']==wide['up']==exact['v']['0.70.0'][0]
            log.append(entry)
            print(cell,wide,entry['wall'],entry['peak'],flush=True)
            save(f'qa/root{cell}.json',entry)
    finally:lab.close();w.close()
if __name__=='__main__':main()
