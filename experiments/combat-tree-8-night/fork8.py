"""Counterfactual repricing. Hold a common observed prefix, never a future. Separate actual outcomes."""
from dev8 import *
from concurrent.futures import ProcessPoolExecutor,as_completed
from multiprocessing import get_context
def route(s):return s['menus'][s['winner']]
def pivot(x,y):
    if 'rows'not in x or 'rows'not in y:return None
    for step,(u,v)in enumerate(zip(x['rows'],y['rows'])):
        assert u['k']==v['k']
        a=u['s'];b=v['s']
        if 'winner'in a and 'winner'in b and route(a)!=route(b):
            if a['menus']!=b['menus']:return None
            return dict(step=step,key=u['k'],front=x['tape'][:step],menus=a['menus'],i=a['winner'],j=b['winner'],
                first=a['q'],second=b['q'],turn=u['t'],hp=u['hp'],info=[a['evidence'],b['evidence']])
        if u['a']!=v['a']:return None
    return None
def choose(roots,a,b,max_per,stamp):
    taken=set();rows=[]
    def grab(r,why):
        rows.append(dict(r,pick=why))
        taken.add(r['donor'])
    for cell in CELLS:
        eligible=[r for r in roots if r['cell']==cell]
        avail=sorted(eligible,key=lambda r:sha(raw([stamp,r['key']])))
        used=0
        for r in avail:
            if used>=max_per:break
            if r['donor']in taken:continue
            grab(r,'hash');used+=1
    for sign,why in [(1,'loss'),(-1,'gain')]:
        for r in sorted(roots,key=lambda r:(sign*(r['won'][1]-r['won'][0]),sign*r['change']))[:2]:
            if not any(q['key']==r['key']for q in rows):grab(r,why)
    return rows
def from_dev(label,a,b,max_per):
    base=f'study/{label}'
    design=get(base+'/study.json')
    arms=design['arms']
    changes=[];different=0;total=0
    for c,n,i,j in design['targets']:
        p=f'{base}/{c}/{n:04}.gz'
        x=get(p)
        u,v=[x['arms'][key]for key in (a,b)]
        if 'gap'in u or 'gap'in v:continue
        assert x['pos']==[i,j];total+=1
        different+=u['tape']!=v['tape']
        f=pivot(u,v)
        if f is None:continue
        changes.append(dict(cell=c,k=n,req=[i,j],source=p,enc=x['enc'],donor=x['donor'],change=v['settled']-u['settled'],
                won=[u['won'],v['won']],paid=[u['paid'],v['paid']],**f))
    chosen=choose(changes,a,b,max_per,'dev/'+label)
    meta=dict(n=total,different=different,common=len(changes),baseline=arms[a],counter=arms[b],tag=design['tag'])
    return meta,chosen
def independent_key(label,index,j):
    return int(sha(raw(['TREE-8 confirmation',label,index,j]))[:16],16)
def compact(host,request,cfg,first,expected,check):
    z=host.ask(**request,cfg=cfg,first_cfg=first)
    assert 'gap'not in z,z.get('gap')
    assert z['entry']['key']==expected['key']
    act=z['rows'][0]['s']
    assert act['menus']==expected['menus'] and act['winner']==expected['j'if first else 'i']
    tape=[r['a']for r in z['rows']]
    assert tape[:len(route(act))]==route(act)
    paid=[r['paid']for r in z['rows']]
    assert z['paid']==sum(max(0,a-b)for row in paid for a,b in row)
    if check:
        cold=host.ask(**request,tape=tape)
        assert all(z[k]==cold[k]for k in ('entry','hp','won','paid','drinks','discards'))
        assert [r['paid']for r in cold['rows']]==paid
        assert [r['k']for r in cold['rows']]==[r['k']for r in z['rows']]
    return dict(win=z['won'],hp=z['hp'],paid=z['paid'],drink=z['drinks'],discard=z['discards'],actions=tape,
        time=z['wall'],trace=sha(raw(paid)),keys=sha(raw([r['k']for r in z['rows']])))
def work(label,i):
    base='reprices/'+label
    plan=get(base+'/plan.json')
    row=plan['rows'][i];q=plan['details']
    tag=plan['tag']
    assert digest(binary(tag))==plan['exe']
    if plan['group']=='frozen':
        assert digest(OUT/'freeze.json')==q['freeze']
        req=dict(seed=row['req']['seed'],prefix=list(row['req']['prefix']))
    else:
        assert plan['group']=='dev'
        req=sample(plan['group'],*row['req'])[0]
    req['prefix']+=row['front']
    assert row['key']and row['i']!=row['j']
    with closing(Host(tag))as host:
        for start in range(0,plan['depth'],8):
            path=f'{base}/f{i:03}/b{start:03}.gz'
            if (OUT/path).exists():continue
            if plan['group']=='frozen'and remain()<q['review_reserve']:return -1
            batch=[]
            for j in range(start,min(start+8,plan['depth'])):
                salt=independent_key(label,i,j)
                request=dict(req,condition=salt)
                seq=[('U',q['baseline'],None),('first',q['baseline'],q['counter']),('E',q['counter'],q['counter'])]
                at=(i+j)%3
                ret={}
                for arm,policy,first in seq[at:]+seq[:at]:
                    ret[arm]=compact(host,request,policy,first,row,j%8==0)
                batch.append(dict(salt=salt,out=ret))
            save(path,orjson.dumps(batch))
    return i
def run(label,tag,details,rows,dose,workers,group='dev'):
    verify();assert rows and 1<=workers<=6
    base=f'reprices/{label}'
    plan=dict(details=details,rows=rows,depth=dose,group=group,tag=tag,exe=digest(binary(tag)),code=pins(),at=now())
    if not (OUT/base/'plan.json').exists():save(base+'/plan.json',plan)
    locked=get(base+'/plan.json')
    assert all(locked[k]==plan[k]for k in ('details','rows','depth','group','tag','exe'))
    info('repricing',len(rows),dose,workers,details.get('different'))
    with ProcessPoolExecutor(max_workers=workers,mp_context=get_context('spawn'))as pool:
        fs=[pool.submit(work,label,i)for i in range(len(rows))]
        for j,f in enumerate(as_completed(fs),1):
            if j%2==0 or j==len(rows):info('reprice',j,len(rows),f.result())
            else:f.result()
if __name__=='__main__':
    label,tag,study,a,b,n,dose,workers=sys.argv[1:]
    run(label,tag,*from_dev(study,a,b,int(n)),int(dose),int(workers))
