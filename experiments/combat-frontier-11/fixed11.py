"""Precommit adaptive choices before touching evaluation labels. Separate matched-batch C replay."""
from demo11 import *
from passage7 import choose,baseprice
from adaptive7 import rank,aggregate
import generate
ARMS=['Plan','KB','KA','K0']
class Record(Leaf):
    def update(self,msg):
        job=self.job
        out=super().update(msg)
        if self.q['step']==at:
            # Pack.unpack is run by the controller itself. The full public boundaries are retained here.
            stages.append((job,msg))
            if len(stages)==1:request.append(self.q)
        return out
def collect(folder,part,parts):
    global at,request,stages
    verify('CONFIRM')
    ix=read(H/'fixed.gz') if folder=='fixed' else list(jobs('dev'))[:3]
    todo=[(i,r,entry(r),t,W/folder/(t['root']+'.gz')) for i,r,t in ix if i%int(parts)==int(part) and not(W/folder/(t['root']+'.gz')).exists()]
    preload(ARMS[1:]);ts=tick(folder+part,True)
    with closing(connect())as host:
        public7.dispatch=Record
        for i,r,b,t,p in todo:
            at=t['step'];bundle={}
            for name in ARMS:
                request=[];stages=[]
                x=run(host,b,'Adapter'if name=='Plan'else name,dict(audit_force=t['prefix']),True)
                w=x['world'];l=w['search_log'][0];f=l['f6'];s=f['result7']
                assert l['step']==at and w['tape'][:at]==t['prefix'] and f['offer']['words']==t['words']
                assert len(request)==1 and sig(request[0]['board'])==t['base'] and len(s['steps'])==len(stages)
                assert w['tape'][at:at+len(f['commit'])]==f['commit']==t['words'][f['pick']]
                if name=='Plan':q=request[0];old=stages;assert 'base'in s
                else:
                    assert request[0]['board']==q['board']
                    # identical C1 trials, legacy menu and base before applying the leaf
                    assert stages[0][0]==old[0][0] and stages[0][1]['columns']==old[0][1]['columns'] and stages[0][1]['deck']==old[0][1]['deck'],(stages[0][1].keys(),h.compare.delta(stages[0][1]['columns'],old[0][1]['columns']))
                bundle[name]=dict(log=l,pick=f['pick'],wall=x['wall'],hp=w['settled'][0]['hp'],trace=x['trace11'][0])
            store(p,dict(i=i,r=r,t=t,q=q,old=old,arms=bundle))
            if i%8==0:print(i,[x['pick']for x in bundle.values()],flush=True)
            guard(False)
        assert not host.identity()['denied']
    log(H/f'{folder}_capture{part}_{time.time_ns()}.json',dict(start=ts,end=tick(folder+part)))
def same(x,m):
    base=x['arms']['Plan']['log']['f6']['result7'];words=x['t']['words']
    v=[];step=[]
    for k,(job,msg)in enumerate(x['old']):
        if job['depth']and m:
            class Price:
                def score(_,q):
                    return None,m.prices([r['end']for r in q['c_menu']],q['deck'],job['depth'])
            block=aggregate(job,msg,words,Price())
        else:block=base['steps'][k]
        scores=[None]*len(words)
        for j,y in zip(job['indices'],block['values'],strict=True):scores[j]=y
        v.append(scores);step.append(block['values'])
    c,r=v[:2];first=rank(c,1.)[1];pooled=baseprice(c,r);provisional=rank(pooled,1.)[1]
    values=pooled;pick=provisional
    if len(v)==4:
        u,d=v[2:]
        costs=[None if None in a else .15*a[0]+.25*a[1]+.30*a[2]+.30*a[3]for a in zip(c,r,u,d)]
        if costs[0]is not None and costs[provisional]is not None:
            values=costs;pick=choose(values,.1*3)
            if pick and pick!=provisional and values[pick]<values[provisional]+.35:pick=provisional
    else:assert len(v)==2
    if m is None:
        assert (pick,provisional,first)==(base['pick'],base['base'],base['initial'])
        assert all(a==b or abs(a-b)<1e-6 for a,b in zip(values,base['values']))
    return dict(c=c,first=first,provisional=provisional,pick=pick,values=values,steps=step)
def replay(folder):
    verify('CONFIRM')
    preload(ARMS[1:])
    engines['Mask']=Quotes(engines['KB'].m,True)
    for seed in [111,112]:
        for k in ARMS[1:]:engines[k+str(seed)]=Quotes(load(model(k,seed)))
    todo=sorted((W/folder).glob('*.gz'));out=[];picklist=[]
    for p in todo:
        x=read(p);t=x['t'];k=t['root']
        a=x['arms'];seq=[a[m]['pick']for m in ARMS];i=seq[0]
        frozen={'Plan':same(x,None)}
        for m,e in engines.items():
            e.reset();frozen[m]=dict(same(x,e),stats=e.counts)
            if m in a:
                v=a[m]['log']['f6']['result7']['steps'][0]['values']
                assert all(u==w or abs(u-w)<.0002 for u,w in zip(v,frozen[m]['c']))
        z=frozen['Plan']['values']
        alt=[j for j in range(len(z))if i!=j]
        close=min([j for j in alt if z[j]!=None],key=lambda j:abs(z[j]-z[i]),default=alt[0])
        draw=min(alt,key=lambda j:sig([k,j,11021]))
        take=list(dict.fromkeys([*seq,close,draw]))
        out.append(dict(root=k,i=x['i'],id=x['r']['id'],cell=x['r']['cell'],donor=x['r']['donor'],take=take,
                        picks=dict(zip(ARMS,seq)),competitor=close,random=draw,freeze=frozen,sha=digest(p)))
        picklist.append((x['i'],[x['r'],t['prefix'],[t['words'][j] for j in take],k]))
    out.sort(key=lambda u:u['i']);dest=H/(folder+'union.gz')
    if folder=='fixed':assert [r['i']for r in out]==list(range(96))
    store(dest,dict(info=out,seq=[r for i,r in sorted(picklist)]))
    print(len(out),sum(len(z['take']) for z in out),sum(z['picks']['KB']!=z['picks']['Plan']for z in out))
    if folder=='fixed':pin('PICKS',dict(parent=digest(D/'CONFIRM.json'),n=len(out),columns=16,conditional='4, 5/T subset, 6/high density subset'),[dest,D/'CONFIRM.json',E/'fixed11.py',E/'generate.py'])
def price(g,part,parts):
    verify('PICKS')
    seq=read(H/'fixedunion.gz')['seq']
    if g=='Plan16':generate.produce(g,seq,16,4,int(part),int(parts))
    elif g=='Plus32':generate.produce(g,seq[:8],32,6,int(part),int(parts))
    else:
        assert g=='Tree4'
        from teacher8 import teacher,continuation
        with closing(teacher())as engine:
            for i,(r,p,ws,k)in enumerate(seq[:16]):
                if i%int(parts)!=int(part):continue
                dest=W/g/(k+'.gz')
                if dest.exists():continue
                b=entry(r);rows=[]
                for u in range(4):
                    key=1125000000000000+i*1000003+u*193
                    for a in list(range(len(ws)))[::1-2*(u%2)]:
                        t=time.monotonic()
                        x=continuation(engine,b,p+ws[a],len(p),key)
                        rows.append(dict(a=a,u=u,key=key,hp=x['settled'],tape=x['tape'],s=time.monotonic()-t))
                store(dest,dict(id=r['id'],root=k,i=i,step=len(p),words=ws,rows=rows))
                print(k,flush=True);guard(False)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
