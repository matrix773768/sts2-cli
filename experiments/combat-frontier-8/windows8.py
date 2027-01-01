from lab8 import *
from lock8 import f4
from wire8 import pinrow,cards,counts
sys.path.insert(0,str(E.parent/'combat-frontier-3'));import exact3 as ex
sys.path.insert(0,str(E.parent/'combat-frontier-4'));import audit_math as ref
exe=W/'bin/proto.exe'
def textbag(b):return ''.join(str(i+1)*k for i,k in enumerate(counts(b,5)))
def audit(raw,oracle,hp,z):
    weights=Counter(oracle.roots(hp,z));cost=terminal=F(0);c=Counter()
    check=False
    for l in raw.decode().splitlines():
        if l=='.':break
        k,key,*r=l.split()
        if k=='S':
            assert not weights and terminal==1 and abs(float(r[1])-float(cost))<1e-9
            assert int(r[0])==c['states'];check=True;continue
        assert k=='P'
        t,life,_,v,v2,p,q,q2,h,deck,b,top,e,d,m=map(int,r[:15])
        s=t,life,textbag(h),textbag(b),str(top)if top else '',e,d
        mass=weights.pop(s);assert mass>0 and abs(float(mass)-float(r[15]))<1e-10
        c['states']+=1
        steps=[j+1 for j,k in cards(r[16])]
        stop=False
        for action in steps+[0]:
            if action==3 and int(r[17]):action=30+int(r[17])
            assert action in ex.actlist(oracle.deck,s),(s,action,steps)
            if action>=30:c['pin']+=1
            if action in (4,5):
                c['draw']+=1;c['reshuffle']+=not s[3]
            paid,out,n=oracle.edges(s,action)
            if not out or action in (0,4,5)or action>=30 or action==3:
                assert paid==int(r[18])
                cost+=paid*mass
                if not out:terminal+=mass
                else:
                    assert sum(k for _,k in out)==n
                    for u,w in out:weights[u]+=mass*w/n
                stop=True;break
            assert n==1 and not paid and len(out)==1
            s=out[0][0]
        assert stop
    assert check
    return cost,c
def pins(tag,test=False):
    verify('M_LOCK');out=[]
    for deck in ([0x11124]if test else [0x11124,0x11125,0x11135,0x11136]):
        oracle=ex.Table(ex.tokens(deck),12)
        for hp,z in ([(51,1)]if test else itertools.product([33,42,51],[1,2,3])):
            mark=ROOT/f'combat-frontier-3/m/{deck}-{hp}-{z}-D.gz'
            baseline=get(mark);opt=F(baseline['opt'])
            for depth in (2,0):
                file=W/tag/f'{deck}-{hp}-{z}-{depth}.gz'
                if not file.exists():
                    t=time.perf_counter()
                    raw=subprocess.check_output([exe],input=pinrow(deck,hp,z,depth).encode())
                    log(file,dict(seconds=time.perf_counter()-t,raw=raw.decode(),source=digest(mark)))
                obj=get(file)
                assert obj['source']==digest(mark)
                paid,meta=audit(obj['raw'].encode(),oracle,hp,z)
                assert paid>=opt
                out.append(dict(deck=hex(deck),hp=hp,z=z,detail=depth,cost=str(paid),opt=str(opt),loss=float(paid-opt),
                    seconds=obj['seconds'],states=meta['states'],pin=meta['pin'],draw=meta['draw'],shuffle=meta['reshuffle']))
                if test:
                    independent=ex.Table(ex.tokens(deck),baseline['end_depth'])
                    assert sum(w*independent.bound(s)[0]for s,w in independent.roots(hp,z).items())==opt
                    assert all(independent.bound(s)==(independent.bound(s)[0],)*2 for s in independent.roots(hp,z))
            tick(tag)
        print(deck,len(out),out[-2],flush=True)
        oracle.transition.cache_clear();oracle.belief.cache_clear()
    table(tag.upper(),out)
    print([(d,st.mean(v['loss']for v in out if v['detail']==d))for d in [2,0]])
def ask(req):
    data=subprocess.check_output([exe],input=''.join(req).encode()).decode().splitlines()
    assert len(data)==2*len(req)and all(v=='.'for v in data[1::2])
    lines=[x.split()for x in data[::2]]
    assert all(l[0]=='V'and l[2]=='false'for l in lines)
    return [float(l[1])for l in lines]
def window():
    verify('M_LOCK')
    orig=rows(R/'docs/combat-frontier-7/HAND.csv')
    out=[];switch=defaultdict(list)
    for r in orig:
        deck='S'*int(r['s'])+'D'*int(r['d'])+'K'*int(r['k'])
        hp=int(r['hp'])-21;x=int(r['x']);y=int(r['y'])
        vals=[ref.truth(deck,hp,x,y,i,'B'*i)for i in [1,0]]
        delta=vals[1]-vals[0]
        switch[(hp,deck,tuple(sorted((x,y))))].append(delta)
        a,b,u,v=ask([f4(r,i,s)for s in [0,3]for i in [1,0]])
        assert abs(a-float(vals[0]))<1e-8 and abs(b-float(vals[1]))<1e-8
        out.append(dict(j=r['j'],pin=str(vals[0]),plain=str(vals[1]),truth=str(delta),full=b-a,low=v-u,lowError=abs(v-u-float(delta)),
             flip=int((round(v-u,8)>0)!=(delta>0)and delta!=0)))
    assert len(out)==288
    print('ties',sum(t['truth']=='0'for t in out),'flips',sum(t['flip']for t in out),'groups',Counter(len(k)for k in switch.values()),sum(min(k)<0<max(k)for k in switch.values()))
    table('HAND',out)
if __name__=='__main__':
    if sys.argv[1]=='window':window()
    else:pins(sys.argv[1],sys.argv[1]=='pinPilot')
