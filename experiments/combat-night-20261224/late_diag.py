"""Same frozen arms, same donor rows and signatures, extra instrumentation on a locked subset.
This module cannot choose a new strategy, aggregate into the primary costs, or launch natural fights."""
import rootpanel as r
from nbase import *
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor,as_completed
from ncp import csvtext
HITS=('lose_win','gain_win','drop_p_win','better_win','worse_win')
def identify(root,detail,n):
    rows=read(root/'main/roots.gz')
    assert read(root/'main/second.gz')['rows']==fh(root/'main/roots.gz')
    touched={q['id']for vs in rows.values()for q in vs if any(q[x]for x in HITS)}
    if detail:return sorted(i for i in touched if i>=n)
    return list(range(n))
def run(tag,kind='prefix'):
    assert kind in ('prefix','differences')
    spec=read(T/'root-freeze.json');assert tag==spec['args'][0]
    p=r.ROOT/tag;cfg=read(p/'lock.json');done=read(p/'done.gz');roster=read(p/'roster.gz')
    assert cfg['source']=='late' and done['lock']==fh(p/'lock.json') and cfg['roster']==fh(p/'roster.gz')
    assert cfg['codes']==spec['codes']==r.codes() and cfg['order']==spec['args'][6].split(',')
    assert spec['diagnosis']==fh(Path(__file__))
    iscase=kind=='differences';size=spec['front'];idx=identify(p,iscase,size)
    if iscase and not idx:
        put(p/'no_more.json',dict(checked=fh(p/'main/second.gz')))
        print('no additional discrepancies');return
    checktime(1200);guard(1.6e9)
    path=r.ROOT/(tag+('cases'if iscase else'link'))
    build=cfg['build'];assert r.binary(build)['sha256']==spec['exe']
    assert all(cfg['cfg'][k]==r.policy(k)for k in cfg['order'])
    conf={k:dict(z,npoints=True,diagnosis=True,ndetail=iscase)for k,z in cfg['cfg'].items()}
    rows=[roster[i]for i in idx]
    r.prepare(path,build,'extra witness only. Excluded from primary estimates')
    raw_keep=min(len(rows),32 if iscase else 8)
    n=8 if iscase else 11
    lock=dict(cfg,order=cfg['order'],cfg=conf,source='late',main=fh(p/'done.gz'),indices=idx,kind=kind,
              flags='lrecord'if iscase else'link',size=len(rows),n=n,detail=raw_keep,roster=put(path/'roster.gz',rows),
              cost='ex-post diagnostic only',at=now())
    put(path/'lock.json',lock);started=clock();cpu=r.accounting();refs={}
    with ProcessPoolExecutor(n,initializer=r.init,initargs=(path,mp.Value('i',0),0))as ex:
        assert all(v.result()for v in [ex.submit(r.warm,t)for t in range(n*2)])
        jobs=[ex.submit(r.query,(j,record,cfg['order'],conf,raw_keep))for j,record in enumerate(rows)]
        work=clock();net=r.accounting()
        for z in as_completed(jobs):
            i,d,t,price=z.result();refs[str(i)]=[d,t,price]
            if len(refs)%150==1:print(tag,kind,now(),len(refs),len(rows),round(guard()['free']/1e9,2),flush=True)
        wall=clock()-work;paid=r.accounting()-net
    assert len(refs)==len(rows)
    put(path/'done.gz',dict(files=refs,at=now(),lock=fh(path/'lock.json'),wall=wall,cpu=paid,elapsed=clock()-started,job=r.accounting()-cpu))
def lines(q):
    return [[v[0],v[3],v[7],v[6]]for v in q['outcomes']if v[1]=='win']
def audit(tag):
    p=r.ROOT/tag;a=read(p/'done.gz');t=read(p/'lock.json')
    assert a['lock']==fh(p/'lock.json')
    ledger=read(p/'main/roots.gz');names=t['order']
    cases={q['id']for vs in ledger.values()for q in vs if any(q[x]for x in HITS)}
    visited=set();totals=Counter();evidence=[];act=[];details=[];block=[]
    s=read(T/'root-freeze.json')
    for kind in ('link','cases'):
        d=r.ROOT/(tag+kind)
        if not d.exists():
            assert kind=='cases'and read(p/'no_more.json')['checked']==fh(p/'main/second.gz')
            continue
        q=read(d/'done.gz');cfg=read(d/'lock.json');m=read(d/'main/second.gz')
        assert not m['disagreement'] and q['lock']==fh(d/'lock.json') and cfg['main']==fh(p/'done.gz')
        assert cfg['indices']==identify(p,kind=='cases',s['front'])
        evidence.append(dict(sample=kind,size=cfg['size'],proof=fh(d/'main/second.gz'),link=m['links'],raw=len(m['full_raw'])))
        for j,i in enumerate(cfg['indices']):
            f=r.stream(p,i);g=r.stream(d,j)
            assert fh(f)==a['files'][str(i)][0] and fh(g)==q['files'][str(j)][0]
            primary=read(f);shadow=read(g)
            assert i not in visited
            visited.add(i)
            assert all(primary[k]==shadow[k]for k in ('force','pub','locator','enc','ticket'))
            for name,base in primary['data'].items():
                new=shadow['data'][name]
                assert r.essentials(base)==r.essentials(new)
                assert [x[:6]for x in base['outcomes']]==[x[:6]for x in new['outcomes']]
                assert all(base[k]==new[k]for k in ('stats','idx','alternative','replaced','tie','ref'))
                assert all(base['bill'][k]==new['bill'][k]for k in ('lanes','calls','crows','licenses','b','c','more'))
                totals.update(verified=1,options=len(new['outcomes']),conditions=new['bill']['b']+new['bill']['c'])
                if i in cases:
                    newlines=lines(new)
                    best=max([v[1] for v in newlines],default=None)
                    free=min([v[2]for v in newlines if v[1]==best],default=None)
                    chosen=None if new['chosen']is None else new['outcomes'][new['chosen']][:8]
                    act.append(dict(original=i,subset=kind,row=j,enc=primary['enc'],arm=name,wins=len(newlines),
                              first=min((v[3]for v in newlines),default=None),best_hp=best,min_paid_at_best=free,selected=chosen))
                    details.append([i,name,newlines])
    assert cases.issubset(visited)
    put(p/'win-gaps.csv',csvtext(act)if act else '')
    put(p/'win-lines.gz',details)
    put(p/'cold.json',dict(reader=fh(Path(__file__)),primary=fh(p/'done.gz'),cases=len(cases),totals=totals,panels=evidence,
        costs_excluded=True,gaps=fh(p/'win-gaps.csv'),lines=fh(p/'win-lines.gz')))
    print(tag,len(visited),len(cases),totals)
if __name__=='__main__':audit(sys.argv[1])
