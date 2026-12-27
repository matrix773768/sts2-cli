"""Independent rational test of enemy movement, birth order and all lifetime slots."""
from scope8 import *
import rat5,risk7
from fractions import Fraction
def keypack(pack):
    return tuple((a.slot,a.life,a.maximum,a.move,a.voice,a.age,int(a.called))if a.life else (-1,0,a.maximum)for a in pack)
def index_key(s):
    by=swarm8.active(s);x=s[3:]
    return tuple((swarm8.ORDER.index(by[t]),x[swarm8.lane(0,by[t])],x[247+by[t]],x[242+by[t]],x[257+by[t]],x[252+by[t]],x[262+by[t]])if t in by else (-1,0,x[272+t])for t in range(x[241]))
def run(tag,label,count):
    preflight();bind8()
    p=Probe('g3')
    try:
        req=risk7.case(risk7.domain('diagnostic')[1],'TWO_TAILED_RATS_NORMAL',[])
        f,=p(**req)
    finally:p.close()
    g=Game8(f);pack0=rat5.start(f)[0].pack
    assert keypack(pack0)==index_key(g.init)
    tested=set();logs=[];cross=Counter()
    with worker8(tag)as u:
        for rep in range(int(count)):
            pack=pack0;s=g.init
            for turn in range(12):
                live=[j for j,r in enumerate(pack)if r.life]
                # Death interventions span full and partially filled boards.
                if len(live)>=2 and ((rep%5 and (turn+rep)%4==0) or len(live)==5 and turn%2):
                    t=live[(rep//3+turn)%len(live)]
                    pack=tuple(v._replace(life=0)if i==t else v for i,v in enumerate(pack))
                    z=list(s);z[3+swarm8.lane(0,swarm8.active(s)[t])]=0;s=tuple(z)
                assert keypack(pack)==index_key(s)
                target=rat5.enemy(pack)
                key0=keypack(pack)
                if key0 not in tested:
                    tested.add(key0)
                    oracle=Counter()
                    for row,mass in target:oracle[keypack(row)]+=mass
                    v=list(s);v[243]=1
                    c,_,_,d,rows=u.step(g,tuple(v),0)
                    model=Counter()
                    for n,y in rows:model[index_key(y)]+=Fraction(n,d)
                    assert not c and sum(model.values())==1 and model==oracle,(key0,d)
                    cross[str((len(pack),len(swarm8.active(s)),int(any(a.life and a.move==3 for a in pack))))]+=1
                    logs.append(dict(root=key0,denominator=str(d),states=len(rows),result=sha(raw(sorted((k,str(v))for k,v in model.items())))))
                pack=target[(turn*97+rep*11+rep//2)%len(target)][0]
                # Re-encode the oracle result from the public roster alone.
                x=[0]*KEYS;x[241]=len(pack)
                for i,r in enumerate(pack):
                    x[272+i]=r.maximum
                    if not r.life:continue
                    j=swarm8.ORDER[r.slot];x[swarm8.lane(0,j)]=r.life
                    x[242+j],x[247+j],x[252+j],x[257+j],x[262+j],x[267+j]=r.move,r.maximum,r.age,r.voice,int(r.called),i
                s=(0,0,0,*x)
    result=dict(distinct=len(logs),edges=sum(z['states']for z in logs),cases=dict(cross))
    print(result)
    save('fixture/'+label+'.gz',dict(tag=tag,input=req,results=result,proof=logs))
if __name__=='__main__':run(*sys.argv[1:])
