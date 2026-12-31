"""Offline experiment driver. Prepare input separately to remove carrier files."""
import time
birth=time.perf_counter_ns()
from host5 import *
def pack(cases,name):
    slim=[]
    for r in cases:
        p=L/f"combat-tree-8-night/run01/p2/dev/{r['i']:04}.gz"
        assert r in select('t')+select('h')+historical() and digest(p)==r['prefix']
        b=pv.slim(pv.get(f"p2/dev/{r['i']:04}.gz")['world'],r['j'])
        assert str(b['act'])+b['room']==r['cell']
        slim.append([r,b])
    record(HOST/(name+'.gz'),slim)
def play(name,inputs,tag,modes,begin=0,end=None):
    jobs=get(HOST/(inputs+'.gz'))[begin:end]
    root=W/name
    assert not root.exists()
    with closing(Host(tag))as h:
        print('ready',tag,round(h.load/1e9,2),flush=True)
        for r,b in jobs:
            for mode in modes:
                t=h.fight(b,int(mode in 'px'),mode in 'dx')
                w=t['world'];assert all('f5'in l for l in w['search_log'])
                record(root/mode/(r['id']+'.gz'),dict(case=r,b=b,result=t))
                print(mode,r['id'],w['settled'][0]['hp'],len(w['search_log']),round(t['wall'],3),flush=True)
        record(HOST/(name+'.json'),dict(total=tick()-birth,**h.identity()))
if __name__=='__main__':
    if sys.argv[1]=='pack':pack(dict(pilot=pilot,dev=dev,locked=sample,history=historical)[sys.argv[2]](),sys.argv[2])
    else:play(*sys.argv[1:5],*map(int,sys.argv[5:]))
