"""Public inputs only. Diagnostic states are outside the migration roster."""
from site6 import *
from fractions import Fraction as F
from contextlib import ExitStack
import traceback
from play5 import cpu,path,flat
NAMES='BLPITHR'
def config(a='P',nodes=2200,tries=4,top=4,atoms=420,depth=1,gate=0,threshold=0):
    return [NAMES.index(a),nodes,tries,top,atoms,depth,gate,threshold]
@contextmanager
def serve(tag):
    d=OUT/'build'/tag;f=d/'serve.exe'
    assert get(d/'meta.json')['sha']==digest(f)
    with subprocess.Popen([f,G1],stdin=-1,stdout=-1,env=dict(os.environ,MODELS_N5=old.weights(MODELS),RUST_MIN_STACK='16777216'))as p:
        try:yield p
        finally:
            if p.poll()is None:p.stdin.close()
            if p.wait():print('bad exit',p.returncode)
def game(p,r,k,x,arm='E',log=0,state=None,budget=None):
    m,b=CONF[arm];before=cpu(p)
    args=[*old.cfg(m,budget or b),*x,k,log,int(state!=None)]
    if state!=None:args.extend([*state,2])
    v=old.ask(p,r,'game6',args);v['cpu']=cpu(p)-before
    return v
def diagnostic(pos):
    if pos==392:y=prev('deeper/392.gz')
    else:
        key={313:'Y-313-2',478:'Y-478-3',72:'E-72-None',53:'early-53-1',126:'early-126-1',231:'early-231-1'}[pos]
        y=prev(f'prices/{key}.gz')
    return group('test')[pos//4],y['states'][y['idx']],y
def prevkey(pos):return prev(f'math/{pos}.gz')['ticket']
def rotate(v,i):
    v=list(v);h=i//2%len(v)
    x=v[h:]+v[:h]
    return x[::-1]if i%2 else x
def valid(v,mode,terms=True):
    if terms:assert old.check(v)
    turn=1;live=False
    for i,t in enumerate(v['T']):
        assert t[0]==i and len(t)==18
        if terms:
            assert t[8]==turn
            assert t[16]==(v['T'][i+1][14]if i+1<len(v['T'])else v['B'][0][2])
        turn+=t[9]
        if live:assert t[4]==2 and t[2]==1
        elif t[4]==1:live=True
        elif t[4]==3:assert mode in (1,3,4,5)
        else:assert not t[4]and t[5]==t[6]
    for j in v.get('J',[]):
        t=v['T'][j[0]]
        assert len(j)==31 and j[2:5]==t[5:7]+t[4:5]and j[12]==t[12]
        if t[4]==1:
            assert mode in (2,5,6)and j[8]<j[5]and j[7]==t[6]!=t[5]
            if terms:assert sum(z[3]for z in v['T'][j[0]:])<=j[9]
    assert not v.get('F')
def prefix(b,v):
    h=next((q[0]for q in v['T']if q[4]),None)
    for z,u in zip(b['T'][:h],v['T'][:h],strict=True):
        assert z[:12]==u[:12] and z[14:]==u[14:]
    if h==None:assert b['B']==v['B']
    else:assert b['T'][h][14]==v['T'][h][14] and b['T'][h][5]==v['T'][h][5]
    return h
def bench(tag):
    pins()
    with serve(tag)as p:
        for pos in (126,53,478,72,313,392,231):
            r,s,y=diagnostic(pos)
            inputs=config('P',32000,1,4,760,2)
            v=game(p,r,0,inputs,log=1,state=s)
            if pos==126:print('T',v['T'][0],'J',v.get('J'),v.get('M',[])[:3])
            valid(v,2,False)
            assert v['T'][0][5]==y['root']['idx']
            a=prior.band(p,r,s,6)
            print(pos,[(z[1],round(z[7]/Q,5),round(z[8]/Q,5)if z[8]<INF else None,z[11],z[12])for z in v.get('A6',[])],
                  v['T'][0][4],v['T'][0][12],a['O'][0][4])
            save(f'bench/{tag}/{pos}.gz',dict(v=v,full=a,inp=inputs))
if __name__=='__main__':bench(sys.argv[1])
