"""End-to-end readback of every commitment, settlement and charge, plus negative probes."""
from envcx import *
import copy,statistics
from coldcx import review
from battlecx import validate
from fixedcx import locked
from pairs import verify
def recompute():
    """Pair raw per-column outcomes by complete binding, outside of tablecx and pairs."""
    import csv
    def rows(k):return list(csv.DictReader((DOC/(k+'.csv')).open(encoding='utf8')))
    def close(r,**values):
        for k,v in values.items():
            assert abs(float(r[k])-v)<1.e-6,(k,v,r[k])
    index={v['r']['key']:v for v in get('choices.json')['items']}
    grid={}
    for p in (OUT/'judge').glob('*.gz'):
        v=read(p)
        base=p.stem.rsplit('-',1)[0]
        t=index[base];offset=(v['start']-t['start'])//4096
        assert t['menu']==v['menu']
        for i,col in enumerate(v['runs'],offset):
            for j,out in zip(v['ids'],col,strict=True):
                key=(base,tuple(t['menu'][j]),i)
                assert key not in grid and 0<=i<16
                grid[key]=out
    assert len(grid)==544
    book=rows('BOOK');slots=rows('SLOTS')
    def utility(v):
        return v[0]+48*int(v[0]>0)
    for row in slots:
        report=[grid[row['key'],tuple(map(int,row['fragment'].split('.'))),i]for i in range(16)]
        close(row,avg=statistics.mean(map(utility,report)),win=sum(h[0]>0 for h in report),
              se=statistics.stdev(map(utility,report))/4)
    for row in book:
        key=row['key'];p=index[key];c=p['groups'][row['stage']]
        j,k=c[row['m']],c[row['ref']]
        close(row,chosen=j,opponent=k,changed=int(j!=k))
        if j==k:
            close(row,n=0,du=0,dc=0,dp=0,paid=0,se=0,rescued=0,lost=0)
            continue
        pairs=[tuple(grid[key,tuple(p['menu'][t]),i]for t in (j,k))for i in range(16)]
        utility_change=[utility(left)-utility(right)for left,right in pairs]
        cost=lambda t:t[1]+128*int(t[0]==0)
        common=[a[1]-b[1]for a,b in pairs if min(a[0],b[0])>0]
        close(row,n=16,du=sum(utility_change)/16,se=statistics.stdev(utility_change)/4,
             rescued=sum(a[0]>0==b[0]for a,b in pairs),lost=sum(b[0]>0==a[0]for a,b in pairs),
             dc=sum(cost(a)-cost(b)for a,b in pairs)/16,dp=sum(a[5]-b[5]for a,b in pairs)/16,
             co=len(common),paid=sum(common))
    native={r['id']:get('native/main/'+r['id']+'.gz')['runs']for r in get('sample.json')['check']}
    for row in rows('FIGHTS'):
        t=native[row['id']];run=t[row['m']];s=run['result']
        close(row,hp=s['settled'],win=int(s['won']),paid=sum(s['fees']),actions=len(s['tape']),
              pot=s['drink'],ms=run['ns']/1.e6,ratio=run['ns']/t['P']['ns'])
    diffs=rows('CONTRAST')
    for row in diffs:
        t=native[row['id']];a,b=(t[row[m]]['result']for m in ('m','ref'))
        co=a['won']and b['won']
        close(row,dhp=a['settled']-b['settled'],win=int(a['won'])-int(b['won']),
              dp=a['drink']-b['drink'],change=int(a['tape']!=b['tape']),co=int(co))
        if co:close(row,paid=sum(a['fees'])-sum(b['fees']))
        else:assert row['paid']==''
    return dict(repriced=len(book),slots=len(slots),contrasts=len(diffs))
def tape(x):
    assert len(x['fees'])==len(x['tape']) and sum(x['fees'])==x['paid']
    assert x['won']==(x['settled']>0)
    if 'rows'in x:assert [q['a']for q in x['rows']]==x['tape']
    return validate(x)
def controls():
    # A new measurement replaces the pending estimate, an interrupted one changes nothing.
    def reprice(ledger,index,value,committed):
        if committed:ledger[index][1:]=[value,True]
        return sum(p*y for p,y,_ in ledger)
    l=[[.1,-3.,False],[.6,0.,False],[.3,-1.,True]]
    for value,ok,ans in [(10.,False,-.6),(1.,True,-.2),(1.,True,-.2)]:
        assert abs(reprice(l,0,value,ok)-ans)<1.e-12
    return 3
def main():
    cfg=locked();n=Counter();raw=Counter();bad=[]
    def reject(name,fn):
        try:fn()
        except (AssertionError,ValueError,IndexError):bad.append(name);return
        raise AssertionError(name)
    def block(x,a):
        assert x['ids']==a['ids'] and len(x['runs'])==4 and x['start']==a['start'] and not x['roll']
    n['replace']=controls()
    for f in (OUT/'m').glob('*.gz'):
        x=read(f)['result'];orig=historical('base/'+f.name)['result']
        assert x['arm']=='M'and all(x[t]==orig[t]for t in ['tape','settled','won'])
        assert x['fees']==orig['math']['paid']and x['paid']==sum(x['fees'])
        timing={'extra_prep','net','ns','order','extra_groupNs','generate','extra_first','back','chance','total'}
        for a,b in zip(x['math']['quotes'],orig['math']['quotes'],strict=True):
            assert set(a)==set(b) and all(a[k]==b[k]for k in set(a)-timing)
            n['compact_quotes']+=1
        n['compact']+=1
    assert n['compact']==3
    ids=set()
    witnesses=get('choices.json')['items'];assert len(witnesses)==64
    for rec in witnesses:
        r=rec['r'];key=r['key']
        u,v=[get(f'live/{h}/{key}.gz')for h in ['trial','inverse']]
        assert u['order']==v['order'][::-1]
        assert digest(OUT/f'live/trial/{key}.gz')==rec['live']
        cold=get(f'blind/{key}.gz')
        guard_receipt=get(f'guard/{key}.gz')
        snapshot=copy.deepcopy(u['runs']['V4']['s'])
        del snapshot['work']
        if snapshot['ss']:del snapshot['ss']['elapsed']
        assert guard_receipt['sha']==sha(rawdata(snapshot))and guard_receipt['checked']
        n['guarded']+=1
        assert cold['match']==rec['live']
        n['cold_targets']+=cold['checks'].get('targets',0)
        n['feature_vectors']+=cold['checks'].get('features',0)
        n['feature_error']=max(n['feature_error'],cold['checks'].get('feature_error',0.))
        n['cold_laws']+=cold['checks'].get('checked_laws',0)
        n['cold_max_err']=max(cold['maxerr'],n['cold_max_err'])
        for m in cfg['methods']:
            s=u['runs'][m]['s'];o=v['runs'][m]['s']
            assert all(s[k]==o[k]for k in ['menu','j','risk','columns','fuel','nodes','commits'])
            assert s['menu'][s['j']][0]==rec['menu'][rec['groups']['final'][m]]
            review(s,raw);review(o,Counter());n['root']+=1
            if m=='V4'and s['ss']['log']and 'charge'not in bad:
                x=copy.deepcopy(s);x['ss']['log'][0][6]+=1.
                reject('charge',lambda:review(x,Counter()))
                x=copy.deepcopy(s);x['ss']['log'][0][4]=1.01
                reject('physical',lambda:review(x,Counter()))
                x=copy.deepcopy(s);x['ss']['pre']=max(100,x['j']+1)
                reject('winner',lambda:review(x,Counter()))
            if m=='same' and s['columns']and 'column'not in bad:
                x=copy.deepcopy(s);x['columns'][0][3]=500
                reject('column',lambda:review(x,Counter()))
        if not rec['ids']:continue
        states=verify(rec)
        idx=int(sha(rawdata(['coldcx',key]))[:8],16)%16
        after=get(f'again/{key}-{idx:02}.gz')
        assert after['ids']==rec['ids'][::-1]and after['start']==rec['start']+(idx<<12)
        for j,z in zip(after['ids'],after['runs'][0],strict=True):
            assert z[:7]==states[j][idx][:7]and z[-1][0][0]==rec['menu'][j]
            n['cold_b7']+=1
        for c in range(cfg['columns']):
            serial=rec['start']+(c<<12)
            assert serial not in ids and (serial>>44)&4095==cfg['domain']
            ids.add(serial)
        for seq in states.values():
            assert len(seq)==16
            n['b7']+=len(seq);n['b7_steps']+=sum(z[2]for z in seq)
        if 'duplicate'not in bad:
            x=get(f'judge/{key}-00.gz');x['ids'].append(x['ids'][0])
            reject('duplicate',lambda:block(x,rec))
            x=get(f'judge/{key}-00.gz');x['start']+=1
            reject('serial',lambda:block(x,rec))
    for r in get('sample.json')['check']:
        key=r['id']
        u,v,cold=[get(f'native/{label}/{key}.gz')for label in ['main','reverse','cold']]
        assert u['order']==v['order'][::-1] and u['r']==v['r']==cold['r']==r
        for m in ['P']+cfg['methods']:
            x=u['runs'][m]['result'];z=cold['runs'][m]
            assert u['runs'][m]['status']=='complete' and z['hp']==x['settled'] and z['paid']==x['paid']
            assert v['runs'][m]>0 and u['runs'][m]['ns']>0
            c=tape(x);n['fights']+=1;n['actions']+=len(x['tape'])
            for step in x.get('rows',[]):
                if step['s'] is None:continue
                node=step['s'];review(node,Counter())
                n['native_decisions']+=1
                for rec in (node['ss']or {}).get('log',[]):
                    n[m+'_native_targets']+=rec[3]
            if m=='V4'and 'payment'not in bad:
                for what in ['payment','move','hp']:
                    changed=copy.deepcopy(x)
                    if what=='payment':changed['fees'][0]+=1
                    if what=='move':changed['tape'][0]+=1
                    if what=='hp':changed['settled']+=1
                    reject(what,lambda:tape(changed))
    assert len(bad)==9 and n['root']==320 and n['fights']==192
    n.update(recompute())
    for entry in get('post.json')['plan']:
        assert len(list((OUT/'explain').glob(entry['id']+'-*.gz')))==9
        n['post_cases']+=1
    assert n['post_cases']==2
    assert sum(read(p)['n']['fragments']for p in(OUT/'bindings').glob('*.gz'))==1980
    result=dict(counts=n,rejected=bad,raw=raw,freeze=digest(OUT/'freeze.json'),choices=digest(OUT/'choices.json'),cold=get('independent.json'))
    info(n,bad);save('audit.json',orjson.dumps(result))
rawdata=raw
if __name__=='__main__':main()
