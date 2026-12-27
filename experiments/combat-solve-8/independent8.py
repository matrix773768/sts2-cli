"""Second implementation. Reads raw compressed receipts in schedule order.
No imports from candidate, execution, cold replay or statistics modules."""
from ctx8 import *
import math, statistics, random
from collections import defaultdict,Counter
from fractions import Fraction
from itertools import chain

def bridge_receipts(z,w,r):
    # FULL signs the physical frames. The public reader also restores up to
    # three history facts on frame zero. Rebuild both encodings independently.
    if not hasattr(bridge_receipts,'host'):bridge_receipts.host=Probe('g3')
    x=actual([r])[r['entry']]
    seq=bridge_receipts.host(**x['request'],actions=z['tape'])
    assert sha(raw(seq))==z['full']['fingerprint']
    used=[h for h in ('prior_skills','prior_exhaust','prior_turns')if h in x['request']]
    assert used
    seq[0].update({h:x['request'][h]for h in used})
    assert seq[0]==x['f']and sha(raw(seq))==w['receipt']
    assert [sha(raw(f))for f in seq]==z['hashes']
    return used

def one(record,reader,rawrow,a,rep=False):
    identity=rawrow['public']
    v=record.get('repeat' if rep else 'results',{}).get(a)
    b=reader.get('repeated' if rep else 'arms',{}).get(a)
    if not v:return 'missing',None
    if v.get('error'):return 'error',None
    if not b:return 'unread',None
    if b['ok']!=True:return 'cold-failure',None
    assert v['arm']==a and v['hashes'][0]==identity
    assert len(v['hashes'])-1==len(v['bills'])==len(v['tape'])==b['count']>0
    assert all(type(x)==int and x>=0 for x in v['bills'])
    t=v['clock']
    w=t['end'][0]-t['start'][0];c=t['end'][1]-t['start'][1]
    assert t['wall']==w>0 and t['cpu']==c>=0 and t['end'][2] and t['start'][2]
    dead=int(v['settled']==0)
    assert dead==v['death'] and sum(v['bills'])==v['loss']
    if a in ['P','W']:
        assert len(v['proof'])==64 and v['proof_wall']>0 and v['host'] and v['engine_wall']>0
    else:
        assert b['digest'] and b['steps']==len(v['moves'])
        if v['full']['fingerprint']!=b['receipt']:
            normalized=bridge_receipts(v,b,rawrow)
            assert normalized
        assert v['full']['dead']==dead and not v['off']
        assert list(chain.from_iterable(t['path']for t in v['quotes']))==v['codes']
        assert v['bills']==[sum(max(0,x-y)for x,y in payments)for payments in v['full']['paid']]
        assert sum(v['bills'])==v['full']['loss'] and len(v['law'])==b['steps']
        assert all(0<int(x)<=int(y)for x,y in v['law'])
        for name,action in [('drink','DrinkPotion'),('discard','DiscardPotion')]:
            assert v[name]==sum(m.startswith(action)for m in v['moves'])
    return 'ok',dict(loss=sum(v['bills']),dead=dead,drink=v['drink'],discard=v['discard'],steps=b['count'],wall=w,cpu=c)

def limits(rows,a):
    # Pooled clusters. Recreate the locked seed's iid uniform draws directly.
    groups=defaultdict(list)
    for t in rows:
        if all(t.get(s) for s in ('P','W',a)):
            groups[t['donor']].append((t['room']=='Weak',t['P']['loss']-t[a]['loss'],t['W']['loss']-t[a]['loss']))
    packets=[groups[i]for i in sorted(groups)];m=len(packets)
    if not m:return {}
    def reduce(sample):
        den=[0,0];p=[0,0];w=[0,0]
        for i in sample:
            for r,y,z in packets[i]:
                den[r]+=1;p[r]+=y;w[r]+=z
        f,g=den
        yield 'All',sum(p)/(f+g),sum(w)/(f+g)
        if f:yield 'Normal',p[0]/f,w[0]/f
        if g:yield 'Weak',p[1]/g,w[1]/g
        if f and g:yield 'Half',.5*(p[0]/f+p[1]/g),.5*(w[0]/f+w[1]/g)
    result=defaultdict(list);dice=random.Random(2512719)
    for _ in range(10_000):
        for group,x,y in reduce(int(m*dice.random())for _ in range(m)):
            result[group,'P'].append(x);result[group,'W'].append(y)
    out={}
    for k,x,y in reduce(range(m)):
        out[k]={}
        for b,mean in zip('PW',(x,y)):
            pts=sorted(result[k,b]);n=len(pts)
            out[k][b]=dict(estimate=mean,n=n,ci=[pts[(n-1)//40],pts[(39*n-1)//40]])
    return out

def seconds(rows,a):
    take=[r for r in rows if r.get('P') and r.get(a)]
    if not take:return dict(n=0)
    wall={};cpu={}
    for name,d in [('wall',wall),('cpu',cpu)]:
        for b in ('P','W',a):
            ys=sorted(r[b][name] for r in take if r.get(b))
            if ys:d[b]=[statistics.median(ys),ys[(19*len(ys)-1)//20],ys[-1],sum(ys)]
    def ratio(r):return r[a]['wall']/r['P']['wall']
    worst=max(take,key=ratio);most=max(take,key=lambda r:r[a]['wall'])
    rt=sorted(map(ratio,take))
    return dict(n=len(take),missing=len(rows)-len(take),wall=wall,cpu=cpu,slow=[most['rank'],most[a]['wall']],
                peak=[worst['rank'],worst[a]['wall'],worst['P']['wall']],ratio=[statistics.median(rt),rt[(19*len(rt)-1)//20],rt[-1]],
                pass_all=all(r['fast']and r['common']for r in rows),over=[r['rank']for r in take if ratio(r)>20])

def replay_set(c,label,recheck):
    a=c['arm'];arms=('PW'if label=='transfer'else'P')+a
    roster=read(Z/'schedule'/f'{label}.json')['rows']
    first=read(Z/f'study/valid-{label}.gz')
    assert len(roster)-1==len(first['items'])
    table=D/('PAIRED.csv'if label=='transfer'else'EXTRA.csv')
    with table.open(encoding='utf8')as fp:light=list(csv.DictReader(fp))
    built=[];obs=[];fired=Counter();counts=Counter()
    for j,(t,summary,line) in enumerate(zip(roster[1:],first['items'],light,strict=True),1):
        assert t['key'] not in recheck['seen']
        recheck['seen'].add(t['key'])
        p,q,k=recheck['meta'][t['key']]
        assert k['menu']and p['rank']==q['rank']==k['rank']==t['rank']==line['rank']
        assert t['room']==p['room']==q['room']==line['room']
        assert t['area']==q['area']==line['area'] and t['held']==q['hold']and t['prior']==q['prior']
        assert t['lanes']==q['targets']and t['donor']==sha(p['donor'].encode())[:16]==line['donor']
        assert t['old']==k['previous']==(not q['bars'])
        assert all(summary[key]==val for key,val in t.items())
        if label=='transfer':assert q['hold']and not q['prior']
        rec=Z/f'paired/{label}/{j}.gz';cold=Z/f'cold/cold/{label}/{j}.gz'
        x=read(rec)if rec.exists()else{};u=read(cold)if cold.exists()else{}
        if x:
            assert x['key']==t['key'] and x['tag']==c['tag']
            assert x['order']==''.join(arms[(j+h)%len(arms)]for h in range(len(arms)))
        if u:assert u['key']==x['key'] and u['record']==hashfile(rec)
        b=dict(t,source=label,j=j,common=True)
        for name in arms:
            status,item=one(x,u,p,name)
            prefix='math'if name==a else name
            assert line[prefix+'_state']==status==summary['status'][name]
            if not item:
                b['common']=False;continue
            assert all(int(line[prefix+'_'+k])==v==summary[name][k]for k,v in item.items())
            b[name]=item
        assert b['common']==summary['common']
        val=x.get('results',{});math_arm=val.get(a,{})
        quick='quotes'in math_arm and bool(math_arm['quotes']and math_arm['quotes'][0].get('path'))
        b.update(quoted=int(quick),done=int(a in b),fast=0,retest=0)
        if b.get(a)and b.get('P'):
            old,new=val['P']['clock'],math_arm['clock']
            redo=old['wall']<20000000 or new['wall']>=15*old['wall']or any(
                z['wall']>10**8 and z['cpu']<min(z['wall']-80000000,z['wall']*0.6) for z in (old,new))
            assert redo==('repeat'in x)
            b.update(fast=int(new['wall']<=old['wall']*20),ratio=new['wall']/old['wall'],retest=int(redo))
            assert float(line['ratio'])==b['ratio']==summary['ratio']
            if redo:
                pkt=x['repeat']
                assert x['repeat_order']==''.join(name for name in x['order'][::-1]if name!='W')
                for name in ('P',a):
                    ok,y=one(x,u,p,name,True)
                    if ok!='ok':b['fast']=0;break
                    assert all(v==summary['second'][name][h] for h,v in y.items())
                else:
                    stable=all(val[n][h]==pkt[n][h]for n in ('P',a)for h in ('bills','tape'))
                    rt=pkt[a]['clock']['wall']/pkt['P']['clock']['wall']
                    b.update(ratio2=rt,stable=stable,fast=int(b['fast']and stable and rt<=20))
                    assert rt==summary['ratio2']==float(line['ratio2'])and stable==summary['stable']
        if b['done']:
            d=u['arms'][a]
            counts['history_rebuilt']+=int(math_arm['full']['fingerprint']!=d['receipt'])
            fired.update(d['fired'])
            for v in d['observed']:
                assert int(v[3])>=0 and int(v[4])<=int(v[5]) and int(v[6])>0 and int(v[0])+1<len(math_arm['quotes'])
                obs.append([j,*v])
            counts['quoted']+=len(math_arm['quotes'])
            counts['price_replays']+=d['replayed']
            counts['sides']+=int(bool(d.get('side')))
            counts['steps']+=d['steps']
        for h in ('done','quoted','retest','fast'):
            assert summary[h]==int(line[h])==b[h],(label,j,h,summary[h],b[h])
        built.append(b)
    assert first['fired']==dict(fired)and obs==first['obs']
    assert first['counts']['quotes']==counts['quoted']and counts['price_replays']==first['counts']['requote']
    assert sum(first['alternate'].values())==counts['sides']and sum(fired.values())==counts['steps']
    counts.update(observations=len(obs),unseen=sum(v[4]==0 for v in obs))
    time=seconds(built,a)
    audit=dict(counts=counts,timing=time,sha=hashfile(table))
    if label=='transfer':
        assert len(built)==256 and sum(b['room']=='Normal' for b in built)==184
        assert len(set(t['donor']for t in built))==c['transfer_donors']
        target=read(Z/'study/valid-transfer-stats.gz')
        estimate=limits(built,a)
        assert estimate==target['cluster'] and time==target['timing']
        assert target['seed']==2512719 and target['reps']==10000
        for kind,select in [('group',lambda b:b['room']),('area',lambda b:b['area'])]:
            for k,stats in target[kind].items():
                members=[r for r in built if k=='All'or select(r)==k]
                complete=[r for r in members if r['common']]
                assert len(members)==stats['selected']and len(complete)==stats['pairs']
                assert len({r['donor']for r in complete})==stats['donors']
                for name in arms:
                    for metric in ('loss','dead','drink','discard','wall','cpu','steps'):
                        assert sum(x[name][metric]for x in complete)==stats['counts'][name][metric]
                for name in 'PW':
                    if not complete:continue
                    gap=[x[name]['loss']-x[a]['loss']for x in complete]
                    z=stats[name]
                    assert sum(gap)==z['delta']and sum(gap)/len(gap)==z['improve']
                    assert [min(gap),complete[gap.index(min(gap))]['rank']]==z['worst']
                    assert [max(gap),complete[gap.index(max(gap))]['rank']]==z['best']
                    assert z['rescued']==sum(not x[a]['dead']and x[name]['dead']for x in complete)
                    assert z['reversed']==sum(x[a]['dead']and not x[name]['dead']for x in complete)
        audit['intervals']=estimate
    print(label,counts,time.get('peak'),timestamp(),flush=True)
    return audit,built

def main(stage='all'):
    c=read(Z/'freeze.json');lock=read(D/'LOCK.json')
    assert lock['seal']==hashfile(Z/'freeze.json') and lock['arm']==c['arm']and c['arm']in ('r','j')
    assert all(hashfile(H/k)==v for k,v in c['code'].items())
    assert all(hashfile(Z/k)==v for k,v in c['input_sha'].items())
    assert c['head']==HEAD and c['audit']['bootstrap'][:2]==[2512719,10000]
    assert c['audit']['denominator']==8192
    data=preflight();meta={}
    for p,q,k in zip(data,read(Z/'census.gz'),read(Z/f"scan/{c['scan']}.gz")['rows'],strict=True):
        ident=sha(raw([p['entry'],p['donor']]))
        assert ident not in meta and k['key']==q['id']==ident and k['rank']==q['rank']==p['rank']
        assert k['static']==k['menu']==(not bool(k['blocks']))
        if k['menu']:assert k['legal']>0 and len(k['menukey'])==64
        assert (not k['previous'])==bool(q['bars']) and (not k['previous'] or k['menu'])
        meta[ident]=(p,q,k)
    assert len(meta)==8192 and len({p['donor']for p in data})==2401
    valid={ident for ident,(_,_,k)in meta.items()if k['menu']}
    assert len(valid)==6574
    work=dict(seen=set(),meta=meta)
    res,mainrows=replay_set(c,'transfer',work)
    if stage=='first':print(res['intervals']);return
    extra,other=replay_set(c,'balance',work)
    assert work['seen']==valid
    full=mainrows+other
    assert len(full)==len({t['rank']for t in full})==6574
    table={}
    for label in ['Normal','Weak','All']:
        old=[t for t in meta.values()if label=='All'or t[1]['room']==label]
        new=[t for t in full if label=='All'or t['room']==label]
        table[label]=dict(board=len(old),previous=sum(t[2]['previous']for t in old),static=sum(t[2]['static']for t in old),
           menu=len(new),quoted=sum(t['quoted']for t in new),complete=sum(t['done']for t in new),practical=sum(t['fast'] for t in new),
           refused=sum(not t[2]['menu']for t in old),repeated=sum(t['retest']for t in new),donors=len(set(t['donor'] for t in new)))
    clock=seconds(full,c['arm'])
    out=dict(tag=c['tag'],arm=c['arm'],transfer=res,balance=extra,total=table,timing=clock,seal=lock['seal'])
    print(table,clock,timestamp(),flush=True)
    save(D/'CHECK.json',out)
if __name__=='__main__':
    try:main(*sys.argv[1:])
    finally:
        if hasattr(bridge_receipts,'host'):bridge_receipts.host.close()
