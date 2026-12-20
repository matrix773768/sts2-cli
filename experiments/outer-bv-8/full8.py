"""Exhaustive independent recomputation, with a direct row-to-file index for repeated suffixes."""
from bv import *
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from evidence8 import filecheck
from witness8 import observed
import public8 as pub
import catalog8
import numpy as np
def init(which):
    global actor,torch
    import model8 as m
    torch=m.torch
    m.configure()
    if which=='confirm':
        from scoring import Reader
        actor=Reader('main')
        assert actor.identity==load(OUT/'trained.json')['frozen']
def menu_id(a,r,q):
    p=dict(r['ov_pre'],boss=q['boss'])
    return sig([catalog8.domain_id(p),[pub.fingerprint(x) for x in pub.post(r)]])
def online(p):
    source=load(p)
    seen=Counter();skips=Counter();changed=Counter();keys=[];witness=[]
    for r in source['receipts']:
        s,k=r['seed'],r['arm']
        assert digest(U/r['path'])==r['hash']
        a=load(U/r['path']);w=a['world']
        requests={m['step']:m for m in a['model_requests'] if m['reason']=='candidate'}
        query={x['step']:x for x in a['query']}
        for v in w['rows']:
            t=v['step']
            if t not in requests:continue
            m=requests.pop(t);q=pub.query(w,v,query[t])
            assert query[t]['hash']==sig(q)
            exact=actor.choose(q,k)
            assert all(m[key]==x for key,x in exact.items())
            assert exact['choice']==v['action']
            tag=k+'/'+str(v['ov_pre']['act'])
            seen[tag]+=1;skips[tag]+=int(exact['choice']==exact['ids'][-1]);changed[tag]+=int(exact['choice']!=m['base'])
            witness.append([s,k,t,sig(exact)])
            keys.append([s,k,t,menu_id(a,v,query[t])])
        assert not requests
    return dict(seen=seen,skips=skips,changed=changed,witness=sig(witness),keys=keys)
def labels(p):
    phase=p.parent.name
    src=load(p)
    sh=U/'shards'/phase/p.stem
    meta=load(sh/'meta.gz')
    data=torch.load(sh/'cache.pt',map_location='cpu',weights_only=True)
    flags=data['mask'].numpy();y=data['labels'].numpy()
    tally=Counter();adjust=Counter();omitted=Counter();provenance=[]
    scale=load(OUT/'protocol.json')['train']['scale']
    index=0
    def inspect(key,expected,source):
        nonlocal index
        assert meta['index'][index]==key,(index,meta['index'][index],key)
        assert [v!=None for v in expected]==list(flags[index,:len(expected)])
        assert not flags[index,len(expected):].any()
        for i,v in enumerate(expected):
            if v==None:continue
            n=(scale if key[0]=='future' else [20,1,20,1])[i]
            assert abs(float(y[index,i])*n-v)<2e-5
        tally[key[0]+'/'+source]+=1
        index+=1
    def account(file,h,min_step=-1):
        a=load(U/file);w=a['world'];s=a['seed']
        assert digest(U/file)==h
        mode='natural' if min_step<0 else 'branch'
        begin=index
        q={v['step']:v for v in a['query']}
        current_boss={r['ov_pre']['act']:q[r['step']]['boss'] for r in w['rows'] if r['step'] in q
                      and q[r['step']]['boss'] and not q[r['step']]['after']}
        for f,u in zip(w['settled'],w['ov_fights']):
            j=u['step'];room=f['room'];st=u['entry']
            assert j==f['entry_step']
            if j<=min_step:continue
            act=st['act'];norm=room in ['Weak','Normal']
            enc=room if norm else f['enc']
            if room not in ['Weak','Normal','Elite','Boss'] or act not in current_boss:
                omitted[room]+=1;continue
            visits=sum(1 for z in w['settled'] if z['entry_step']<j and z['room'] in ['Weak','Normal'] and (z['floor']>16)==(act==2))
            if enc not in pub.targets(dict(st,boss=current_boss[act],monster_visits=visits)) or not 0<f['entry']<=st['max']:
                omitted[room]+=1;continue
            adjust[str(f['entry']-st['hp'])]+=1
            net=f['entry']-f['hp']
            inspect(['world',s,j,mode,None,None,enc],[net,int(not f['win']),net if f['win'] else None,f['potions']],mode)
        mid=index
        for r in pub.candidates(a):
            j=r['step'];st=r['ov_post']
            if j<min_step:continue
            if st['act']!=r['ov_pre']['act'] or st['hp']<=0:
                omitted['menu']+=1;continue
            assert w['tape'][j]==r['action']
            inspect(['future',s,j,mode,None,r['action'],q[j]['boss']],observed(a,r),mode)
        provenance.append([file,h,min_step,begin,mid,index])
    for s,file,h,*_ in src['worlds']:account(file,h)
    for s,j,i,old,file,h,_ in src['branches']:
        if not old:account(file,h,j)
    assert index==len(meta['support']['world'])+len(meta['support']['future'])
    assert all(k[0] not in ('world','future') for k in meta['index'][index:])
    return dict(seen=tally,adjustment=adjust,omitted=omitted,provenance=provenance)
def main(name):
    assert name in ('training','dev','confirm')
    root=U/('blocks' if name=='confirm' else 'catalog')/name
    paths=sorted(root.glob('*.gz'))
    result={}
    with ProcessPoolExecutor(4,initializer=init,initargs=(name,)) as pool:
        fn=online if name=='confirm' else labels
        for p,z in zip(paths,pool.map(fn,paths),strict=True):
            result[p.stem]=z
            if len(result)%10==0:print(name,len(result),stamp(),flush=True)
    report={}
    for key in (['seen','skips','changed'] if name=='confirm' else ['seen','adjustment','omitted']):
        report[key]=sum((Counter(z[key]) for z in result.values()),Counter())
    if name=='confirm':
        keys={v[3] for z in result.values() for v in z['keys']}
        train={q[2] for p in (U/'catalog/training').glob('*.gz') for q in load(p)['menus']}
        report.update(unique=len(keys),shared_menus=len(keys&train))
        for arm,info in load(OUT/'behavior.json')['arms'].items():
            for j,d in info['by_act'].items():
                for field,c in [('seen','eligible'),('skips','skip'),('changed','changed')]:
                    assert report[field][arm+'/'+j]==d['totals'].get(c,0)
    else:
        cache=load(U/'cache'/name/'cache.json')
        assert sum(report['seen'].values())==sum(cache['count'][k] for k in ['world','future'])
    dest=U/'reconciliation'/(name+'.gz')
    filecheck(dest,result)
    filecheck(OUT/('recheck-'+name+'.json'),dict(report,digest=digest(dest),blocks=len(paths)))
    print(name,report,stamp(),flush=True)
if __name__=='__main__':run(main)
