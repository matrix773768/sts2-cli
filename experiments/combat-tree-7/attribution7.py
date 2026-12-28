"""Supplemental diagnosis, pre-specified after primary wave zero. Exact frozen TREE-4 v1 modes only."""
from score7 import *
ARMS={'base':[40,58],'known':[44,58],'replay':[41,58],'retry':[42,58],'near':[43,58],'fuel':[40,62]}
def declare():
    z=lock();assert completed()>=512
    assert not (OUT/'side/plan.json').is_file()
    # Same entries, next four keys. Use no winner-based selection.
    keys=z['grid'][512:1024]
    assert len(keys)==512 and {k for _,k,*_ in keys}=={4,5,6,7}
    plan=dict(at=now(),authority=digest(OUT/'lock.json'),original=digest(R4/'build/v1/serve.exe'),program=ARMS,
        keys=keys,seen='First 512 outcomes informed the question. Same historical worlds. No tuning of search or promotion.',
        note='Frozen v1 reference. Audit known-hand reuse, replay without forcing, replay with own reprice, fractional-near and E62. Recheck native P/B/42/E62 in separate logs if time remains.',
        compare=[['known','base'],['replay','known'],['retry','replay'],['retry','base'],['near','retry'],['fuel','base'],['retry','fuel']],
        acceptance='Supplemental diagnostic, no selection for deployment. Run after main timing within remaining window. If main never expands, omit.',
        locked=digest(HOME/'attribution7.py'))
    print('supplement',save('side/plan.json',plan))
def frozen4(p,r,key,mode,b,s=None):
    cfg=old.cfg(0,b);cfg[0]=mode
    out=ask(p,r,'tree4',[*cfg,key,0 if s==None else 11,*(s or []),0])
    if s==None:assert old.check(out)
    return out
def check_plan():
    q=get('side/plan.json');assert q['authority']==digest(OUT/'lock.json') and q['program']==ARMS
    assert q['original']==digest(R4/'build/v1/serve.exe')and digest(HOME/'attribution7.py')==q['locked']
    return q
def execute():
    q=check_plan();z=lock();pop=past('pool.gz');at=elapsed()
    assert completed()>=1024
    def worker(w,tasks):
        with old.serve('v1',MODELS)as p:
            frozen4(p,pop[0],0,40,12)
            for j in tasks:
                ix=512+j;dest=OUT/f'side/games/{ix}.gz'
                if dest.exists():continue
                d,r,key=sample(z,pop,ix)
                v={a:frozen4(p,r,key,*ARMS[a])for a in rotate(list(ARMS),j)}
                for label,base in [('base','E-B'),('retry','E-R')]:
                    b=d['games'][base];u=v[label]
                    assert old.tape(u)==old.tape(b)and u['B'][0][:3]==b['B'][0][:3]
                save(dest,dict(ix=ix,games=v))
                if j%128==0:print(j,elapsed()-at,watch())
    schedule(range(512),6,worker)
def analyze():
    q=check_plan();z=lock();pop=past('pool.gz')
    records=[];totals=Counter();out=[]
    with old.serve('v35p')as tr:
        for j in range(512):
            ix=512+j;d,r,key=sample(z,pop,ix)
            x=get(f'side/games/{ix}.gz');assert x['ix']==ix and list(x['games'])==rotate(list(ARMS),j)
            assert tuple(q['keys'][j])==(ix%128,ix//128,key,r['master'],r['entry'])
            group0={}
            for name,v in x['games'].items():
                frames=old.ask(tr,r,'trace',[key,*sum(old.tape(v),[])])
                assert frames['C']==[[t[3],t[22]]for t in v['T']]and frames['B']==[v['B'][0][1:3]]
                assert sum(k[0]for k in frames['C'])==v['B'][0][0]and v['B'][0][1]
                totals['games']+=1;totals['steps']+=len(frames['C'])
                if name in ('base','retry'):
                    y=d['games']['E-B'if name=='base'else 'E-R']
                    assert old.tape(v)==old.tape(y) and frames['S'][0]==r['state']
                    assert all(code(s)==t[14]for s,t in zip(frames['S'],y['T'],strict=True))
                    totals['matched']+=1
                group0[name]=dict(cost=v['B'][0][0],ms=v['wall']/1e6,cpu=v['cpu']/1e6,
                            pot=sum(a in DRINK for a in flat(v)),moves=flat(v))
            records.append(group0)
    for name,ref0 in q['compare']:
        diffs=[r[ref0]['cost']-r[name]['cost']for r in records]
        vals=[sum(diffs[j::128])/4 for j in range(128)]
        row=dict(arm=name,base=ref0,n=len(diffs),old=mean(r[ref0]['cost']for r in records),
            new=mean(r[name]['cost']for r in records),dose=sum(r[name]['pot']-r[ref0]['pot']for r in records),
            plus_tapes=sum(a>0 for a in diffs),minus_tapes=sum(a<0 for a in diffs),
            changed=sum(r[name]['moves']!=r[ref0]['moves']for r in records),
            base_ms=mean(r[ref0]['ms']for r in records),ms=mean(r[name]['ms']for r in records),
            cpu=mean(r[name]['cpu']for r in records),**interval(vals))
        require7=mean(diffs);assert require7==row['mean']
        print(name,ref0,require7,row['low'],row['high'])
        out.append(row)
    assert len(records)==512
    for r in records:
        b,k,a,t=(r[name]['cost']for name in ('base','known','replay','retry'))
        assert b-t==(b-k)+(k-a)+(a-t)
    table('MODE42.csv',out);save('check/attribution.json',totals);print(totals)
if __name__=='__main__':
    for key in sys.argv[1:]:globals()[key]()
