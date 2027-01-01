"""Replay only. Verify every issued decision, budgets and common witnesses."""
from bridge_f10 import *
import zlib,base64,numpy as np
import truth7 as tr,credit7,audit_f6
from evidence7 import early
import inspect,copy
def weights():
    out={}
    for r in get(H/'models1024.json'):
        if r['seed']==0:
            p=H/'models'/(r['key']+'.npz');assert digest(p)==r['sha']
            with np.load(p,allow_pickle=False)as f:out[r['arm']]={k:f[k].astype(np.float64)for k in f.files}
    return out
def recompute(w,x):
    z=np.maximum(-5,np.minimum(5,x*w['scale']))
    def f(k,x,activate=True):
        y=np.einsum('...i,ji->...j',x,w[k+'.weight'])+w[k+'.bias']
        return y/(1+np.exp(-y))if activate else y
    short=np.column_stack([z[:,:14],z[:,654:661]])
    wide=np.column_stack([f('base',z[:,:654]),f('value',z[:,654:675]),f('time',z[:,675:].reshape(-1,4,27)).reshape(len(x),32),short])
    return 10*(f('head',f('combine',wide),False)+f('linear',short,False)).ravel()
def decide(cfg,entry,prev,stats):
    assert entry['arm']==cfg['neural10']and prev==entry['previous']
    m=entry['words']
    x=np.frombuffer(zlib.decompress(base64.b64decode(entry['vector'])),dtype=np.float32).reshape(len(m),783)
    assert np.isfinite(x).all()and abs(x).max()<=4
    v=recompute(WEIGHTS[entry['arm']],x);pred=entry['values']
    assert abs(v-pred).max()<1e-4
    i=min(range(len(m)),key=lambda k:(-round(pred[k],5),m[k]))
    assert max(v)-v[i]<2e-4
    stats['neural']+=1;stats['changed']+=int(prev!=i)
    return i
# Add precisely one ordinary continuation to the first confirmation tranche.
src=inspect.getsource(credit7.allocation)
amount='len(job[\'keys\'])==max(1,min(180,round(amt*target)))'
assert src.count(amount)==1
ns=dict(vars(credit7))
exec(src.replace(amount,amount+"+int(cfg.get('test8')=='Extra' and depth==0)*cfg.get('more',1)"),ns)
credit7.allocation=ns['allocation']
def check(cfg,a,values,stats):
    base=early(cfg,a,values,stats)
    if 'neural10'in a:return decide(cfg,a['neural10'],base,stats)
    record=a.get('join8')
    if not record:return base
    assert cfg.get('test8')=='Joint'and base==record['previous'] and not a.get('interrupted')
    ids=[i for i,v in enumerate(a['values'])if v is not None]
    q=record['columns'];assert len(q)==2
    stats['evaluated']+=1;u={}
    for i in ids:
        scores=[]
        for k,world in enumerate(q):
            item=world[str(i)];v=item['score']
            if item.get('terminal'):
                assert v==a['steps'][0]['evidence'][i][k]['hp']
            elif v is not None:
                assert v+item['due']>=-1e-8 and abs(v+item['due']-round(v+item['due']))<1e-8
                assert item['states']<=6000 and item['due']>=0
            else:assert item['reason']
            scores.append(v)
        if None not in scores:u[i]=sum(scores)/2
    if len(ids)!=len(u):
        assert not record['differences'];return base
    stats['usable']+=1
    v=a['values'];gain={str(i):.85*(v[i]-v[base])+.15*min(5,max(-5,u[i]-u[base]))for i in ids}
    assert gain.keys()==record['differences'].keys()
    assert all(abs(x-record['differences'][k])<1e-9 and round(x,6)==round(record['differences'][k],6)for k,x in gain.items())
    eligible=[i for i in ids if round(gain[str(i)],6)>.25]
    if not eligible:return base
    stats['rerank']+=1
    return min(eligible,key=lambda i:(-round(gain[str(i)],6),i))
def review(folder,main='forward',back='backward',part='0',parts='1'):
    global WEIGHTS
    WEIGHTS=weights()
    verify('PREDICT')
    g=get(H/'matches'/main/'order.json')
    arms=g['arms'];pilot=g['group']=='pilot'
    if not pilot:assert verify('FINAL')['modes']==arms
    panel=get(H/('pilot.gz'if pilot else 'confirm.gz'))
    t=tick(folder+part,True);h.setup()
    totals=Counter()
    with closing(h.pv.Verify())as v:
        for idx,(r,b)in enumerate(panel):
            if idx%int(parts)!=int(part):continue
            key=r['id'];target=W/folder/(key+'.gz')
            if target.exists():totals.update(get(target)['total']);continue
            entry=h.entry(r,v.probe);assert entry['prefix']==b
            stored={};stats=Counter();summary=[]
            for mode in arms:
                z=get(W/main/mode/(key+'.gz'))
                assert z['mode']==mode and z['case']==r and z['b']==b and not z.get('offline')
                if back!='-':
                    zz=get(W/back/mode/(key+'.gz'))
                    assert tr.semantic(z)==tr.semantic(zz),(mode,key,h.compare.delta(tr.semantic(z),tr.semantic(zz)))
                if mode in WEIGHTS:
                    for l in z['result']['world']['search_log']:
                        f=l['f6'];rec=f.get('result7',{}).get('neural10')
                        if rec:assert rec['words']==f['offer']['words']
                        elif len(f.get('offer',{}).get('words',[]))>1:
                            assert f['result7']['reason']in ('win','alone','none','incomplete'),(mode,key,f.keys())
                seq=tuple(tr.lens(z)[0])
                if seq not in stored:
                    stored[seq]=(mode,tr.cold(v,entry,b,z))
                    stats['unique']+=1
                share,proof=stored[seq]
                a=tr.validate_native(z,proof,check)
                if back!='-':assert tr.validate_native(zz,proof,check)==a
                stats.update(a)
                native=proof['native']
                summary.append(dict(id=key,mode=mode,shared=share,hp=native['settled'],paid=native['paid'],drinks=native['drink'],
                    discard=native['discard'],receipt=h.sig(tr.semantic(z)),counts=a))
                stats['submitted']+=1
            if pilot:
                for mode in ['Joint','Plan','N2']:
                    sample=get(W/main/mode/(key+'.gz'))
                    pr=stored[tuple(tr.lens(sample)[0])][1]
                    altered=copy.deepcopy(sample);altered['result']['world']['tape'][0]+=1
                    try:tr.validate_native(altered,pr,check)
                    except AssertionError:stats['tamper']+=1
                    else:raise AssertionError('bad action allowed')
            log(target,dict(rows=summary,total=stats,witness={a:f for a,f in stored.values()}))
            totals.update(stats);tick(folder+part)
            if idx%10==0:print(idx,totals['unique'],totals['rerank'],flush=True)
    log(H/(folder+part+'.json'),dict(start=t,end=tick(folder+part),stats=totals))
    print(totals['submitted'],totals['unique'],totals['rerank'],totals['tamper'])
if __name__=='__main__':review(*sys.argv[1:])
