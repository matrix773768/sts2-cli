"""Reconstruct final choices, public actions, payments and independent proposal receipts."""
from native import *
from sentinel import audit
import budgetreader as br,math
def delta(left,right,w):
    d=[(b+w if b>0 else 0)-(a+w if a>0 else 0)for a,b in zip(left,right,strict=True)]
    return mean(d),statistics.stdev(d)/math.sqrt(len(d))
def decision(entry,m,at):
    p=entry['resource'];top=entry['best'];opts=entry['options']
    if 'indices'not in p:
        assert p['status'].endswith('gap')and p['committed']==opts[top][0]
        return [0]*7
    assert p['mode']==m and p['original']==top and p['at']==at
    i=[k for k in range(len(opts))if k!=top]
    def worth(k):return delta(entry['grid'][top],entry['grid'][k],46)[0]+.25*(opts[k][1]-opts[top][1])
    ids=[top]+sorted(i,key=worth,reverse=True)[:12]
    assert p['indices']==ids and len(p['rolls'])==len(ids)
    assert all(len(a)==18 for a in p['rolls'])
    assert len(p['future'])==len(ids)
    best=0;nom=top
    for k,j in enumerate(ids[1:]):
        base=.45+.2*(j!=0 and opts[j][2]<0)
        a,b=p['rolls'][0],p['rolls'][k+1]
        d,se=delta(a,b,22)
        br.close(p['parts'][k],delta(a,b,0))
        gain=d+.15*(opts[j][1]-opts[top][1])-.9*(base+.48*se)
        br.close(p['gain'][k],[d,se,gain])
        if d>0 and gain>best:best=gain;nom=j
    assert p['challenger']==nom
    use=top
    phases=[(33,i)for i in ids]
    if nom==top:
        assert p['test']is None and p['status']=='screen'
    elif p['test']is None:assert p['status']=='test_gap'
    else:
        a,b=p['test'];assert len(a)==len(b)==48
        x,se=delta(a,b,22)
        gain=.1*best+x-(.45+.48*se+.2*(nom!=0 and opts[nom][2]<0))
        br.close(p['outcome'],[x,se,gain])
        if gain>0 and sum(v>0 for v in b)>=sum(v>0 for v in a):use=nom
        assert p['status']==('changed'if use!=top else 'test')
        phases.extend([(34,top),(34,nom)])
    assert use==p['actual']and opts[use][0]==p['committed']
    if p['status']!='test_gap':assert [(a,j)for a,j,*_ in p['alloc']]==phases
    total=[0]*7
    for a,j,k,q,r in p['alloc']:
        assert k==(0 if m=='shared'else ids.index(j)) and (a,j)in phases
        if m not in ('own','shared'):assert sum(r)==0
        total=[v+w for v,w in zip(total,q+r,strict=True)]
    return total
def check_trials(record,probe):
    r=record['r'];y=record['result']
    count=used=cases=tail=0
    for o in record['probes']:
        q=o['query'];at=q['step'];salt=q['salt']
        key=lambda tag,i:br.scramble(salt^(0x466e320000000000|(tag<<32)|i))
        assert q['key']==(1<<58)+(key(35,at)&((1<<55)-1))
        assert len({q['key']}|{key(t,i)for t,n in [(31,12),(33,18),(34,48)]for i in range(n)})==79
        assert q['refs']==[u['idx']for u in o['paths']]and len(q['refs'])<=6
        entry=point(y,at);p=entry['resource']
        assert strip(entry)==o['prior']and y['tape'][:at]==o['prefix']
        assert q['anchor']==entry['best']and q['salt']==entry['salt']
        relay.closefloat(q['options'],entry['options'])
        for u in o['paths']:
            j=u['idx'];v=u['receipt'];word=q['options'][j][0]
            assert v['tape']==o['prefix']+word+u['tail']
            assert strip(point(v,at))==o['prior']
            seq=port.frames(r,q['key'],v['tape'],probe,at)
            assert seq[at]['board']['turn']==q['turn']
            assert all(x['board']['turn']==q['turn']for x in seq[at:-1])
            count+=1;tail+=len(u['tail'])
        if 'guard7'in p:
            assert p['guard7']['need']==q['refs']
            for u,w in zip(o['paths'],p['guard7']['evidence'],strict=True):
                idx,head,available,common,n,actions=w
                assert idx==u['idx']and len(u['tail'])>=available>=common>=0 and n==30
                assert actions==q['options'][idx][0]+u['tail'][:common]
                assert head==len(q['options'][idx][0])
                used+=common;cases+=int(common>0)
    assert record['worker_cpu']==sum(t['cpu']for t in record['probes'])
    return count,tail,cases,used
def review(probe,r,j,m,group):
    row=data(answer(group,j,m));y=row['result']
    assert row['r']==r and row['bin']==code(m)and row['arm']==m and row['j']==j
    seq=probe(**port.req(r),actions=y['tape'],init=True)
    assert seq[0]['board']['hp']==row['entry']and seq[-1]['settled']==y['settled']and y['proof']
    assert [x['index']for x in seq[1:]]==y['tape']and bool(y['settled'])==y['won']
    evidence=port.evidence(seq,y['tape'])
    alerts=audit(seq,dict(y,moves=evidence['moves'],log=y.get('log',[])))
    t=data(answer(group,j,'T'))['result']
    resources=[];count=words=cases=valid=0;weights=[0]*7
    if m=='P':
        assert max(y['steps'])<=192 and y['proof']['actual']and y['proof']['outside']
    else:
        assert y['backend']=='native'
        for at,turn,_,_,h in y['log']:
            br.tree(h,at)
            if 'resource'in h:
                p=h['resource'];resources.append(p)
                assert t['tape'][:at]==y['tape'][:at] and point(t,at)==strip(h)
                assert p['turn']==turn and p['at']==at
                assert y['tape'][at:at+len(p['committed'])]==p['committed']
                weights=[a+b for a,b in zip(weights,decision(h,m,at),strict=True)]
            elif 'options'in h and not h.get('clipped'):
                word=h['options'][h['best']][0]
                assert y['tape'][at:at+len(word)]==word
        if m!='T':
            assert len(resources)<=3
            assert row['cfg']['rule']==rule8('r8',m)
            count,words,cases,valid=check_trials(row,probe)
            changed=[p for p in resources if p['status']=='changed']
            assert len(changed)<=1
            if not changed:assert t['tape']==y['tape']
            else:assert changed[0]==resources[-1]
    if group=='repeat':
        earlier=data(answer('native',j,m))
        for k in ('tape','log','won','settled','paid','fees','drink','steps'):
            assert earlier['result'].get(k)==y.get(k),(j,m,k)
        assert [[q['paths'],q['query']]for q in row.get('probes',[])]==[[q['paths'],q['query']]for q in earlier.get('probes',[])]
    return dict(j=j,m=m,i=r['i'],cell=r['cell'],enc=row['enc'],entry=row['entry'],hp=y['settled'],win=int(y['won']),
        drink=y['drink'],paid=y['paid'],moves=len(y['tape']),turn=max(b['board']['turn']for b in seq[:-1]),
        steps=sum(y.get('steps',[])),decisions=len(y.get('log',y.get('steps',[]))),wall=y['whole']/1e6,
        cpu=(y['cpu']+row.get('worker_cpu',0))/1e6,restore=row['wall_prepare']/1e6,proof=y['proof_time']/1e6,
        calls=count,words=words,extended=cases,extra=valid,sites=len(resources),nom=sum(p.get('test')is not None for p in resources),
        gap=sum(p['status'].endswith('gap')for p in resources),accept=sum(p['status']=='changed'for p in resources),
        alert=len(alerts),cross=sum(u['cross']for u in alerts),
        **dict(zip('quotes raised lowered focus mapped surfaces adjusted'.split(),weights)),sha=digest(OUT/answer(group,j,m)))
def panel(group):
    check();pop=roster(group)
    n=6 if group=='pilot'else len(pop)
    metrics=[]
    with closing(port.Paired())as probe:
        for j,r in enumerate(pop[:n]):
            guard()
            for m in ARMS:
                k=f'checked/{group}/{m}-{j}.gz'
                if group!='pilot'and (OUT/k).exists():q=data(k)
                else:
                    q=review(probe,r,j,m,group)
                    if group!='pilot':put(k,q)
                assert q['sha']==digest(OUT/answer(group,j,m))
                metrics.append(q)
            if j%10==0:print(group,j,now(),flush=True)
    print(group,len(metrics),[sum(v[k]for v in metrics)for k in ('moves','calls','sites','nom','gap','accept','alert','cross')])
    if group!='pilot':save(DOC/(group.upper()+'-VERIFIED.csv'),metrics)
if __name__=='__main__':panel(sys.argv[1])
