"""Cold receipt reader. No solver calls. Reconstruct all menus, differences and claimed flips from logs."""
from freeze_d2 import *
from quality_d2 import trial_at
from collections import Counter,defaultdict
from math import fsum,isclose
from statistics import fmean
from cold_d2 import verify_groups
from audit_d2 import prove
import zipfile
def eq(x,y):assert isclose(float(x),float(y),abs_tol=1e-7,rel_tol=1e-9),(x,y)
def rebuild(r,variant,mode,counts):
    obj=trial_at(r,variant);z=obj['trace'];a=obj['ans']
    menu=z['menu'];m=r['arm']=='M'
    assert obj['key']==r['key']and obj['variant']==variant
    if mode=='confirm':
        bits,arms,cost=DIAG[variant]
        assert obj['flags']==bits and r['arm']in arms and int(obj['params']['H_BUDGET'])==cost
        assert obj['tag']==TAG
    if m:
        info=a['report']
        assert len(info['F'])==len(menu)
        # M transports scaled_t, so compare nonnegative integer micro-units exactly.
        for v,f in zip(menu,info['F']):
            assert v[2]>=0 and int(v[2]*1.e6+.5)==f[-1],(r['key'],v[2],f[-1])
        risk=info.get('U12')
        grid=info.get('R12',[])
    else:
        ans=a['s'];risk=ans['risk'];grid=ans['columns']
        assert len(menu)==len(ans['menu'])
        for v,f in zip(menu,ans['menu']):
            assert v[0:3]==f[0:3]and v[6]==f[3]and v[-1]==f[4]
    hp.verify12.cross12.check([int(v[2]*1e6+.5)*1.e-9 for v in menu],z['post'],risk,grid,counts)
    assert not risk or risk[0][0]==z['pre']
    assert z['post']==(a['j']if m else a['s']['j'])
    for v in menu:
        eq(fsum(v[7][4:8]),1)
        assert min(v[7][:8])>=-1.e-8
        assert v[4]-1e-7<=v[2]and (v[5]is None or v[2]<=v[5]+1e-7)
        if v[6]and not m:
            paid=v[2]-fsum(v[8:11]);eq(paid/1000,round(paid/1000))
            assert paid>=-1.e-7
        if obj['flags']&4:assert z['work'][19]==0
    return z
def points(group,counts,seeds):
    p=group.upper()
    rows=table(DOC/(p+'_POINTS.csv'))
    if group=='pilot':rows+=table(DOC/'PILOT_LIMIT.csv')
    groups=defaultdict(list)
    for r in rows:groups[r['key']].append(r)
    for r in indices(group):
        base=trial_at(r,'b')['trace']
        pr=rebuild(r,'prices',group,counts)
        assert all(pr[k]==base[k]for k in ('menu','pre','post','work'))
        finite,basekey,book=pr['book']
        assert (basekey>>48)==0x3caa and basekey not in seeds
        seeds.add(basekey)
        assert len(book)==(96 if group=='pilot'else TICKETS)
        valid=all(None not in line for line in book)
        counts['book_columns']+=len(book);counts['prices']+=len(book)*len(base['menu'])
        counts['invalid_books']+=int(not valid);counts['roots']+=1
        if valid:
            sign=lambda h: (h+48 if h else 0)if finite else -h
            vals=[fmean(map(sign,v))for v in zip(*book)]
        ix=[v[0]for v in base['menu']]
        assert groups[r['key']]
        for row in groups.pop(r['key']):
            c=row['variant'];z=rebuild(r,c,group,counts)
            a,b=[ix.index(z['menu'][z[k]][0])for k in ('pre','post')]
            assert a==int(row['refPre'])and b==int(row['refPost'])
            assert int(row['paired'])==valid
            if valid:
                eq(vals[a]-vals[base['pre']],row['dPre'])
                eq(vals[b]-vals[base['post']],row['dPost'])
                eq(vals[b]-vals[a],row['riskGain'])
                eq(row['adv'],fmean(t[b]-t[base['post']]for t in book))
            if c=='share'or (c=='test'and r['arm']=='M'):
                assert all(z[k]==base[k] for k in ('menu','pre','post','work'))
    assert not groups
def cross():
    lockid=lock()
    c=get('cold.json');assert c['lock']==lockid and c['groups']==verify_groups()
    assert digest(DOC/'FULL.csv')==c['csv'] and len(c['runs'])==64
    for path,s in c['runs'].items():assert digest(OUT/path)==s
    full=table(DOC/'FULL.csv')
    assert len(full)==256
    for row in full:
        v=get('series/'+row['id']+'.gz')['runs'][row['name']]
        if v['status']=='complete':
            u=v['result'];assert row['tape']==sha(raw(u['tape']))
            assert (int(row['won']),int(row['hp']),int(row['paid']),int(row['drink']))==(int(u['won']),u['settled'],sum(u['fees']),u['drink'])
        else:assert row['status']!='FULL'
    for row in table(DOC/'PAIR.csv'):
        da={x['name']:x for x in full if x['id']==row['id']}
        a,b=[da[t]for t in row['comparison'].split('-')]
        for k in ['win','hp','paid','drink']:
            v='won'if k=='win'else k
            if k=='paid'and min(a['won'],b['won'])=='0':assert row[k]==''
            else:assert int(a[v])-int(b[v])==int(row[k])
    checked=Counter();seeds=set()
    for key in ('pilot','confirm'):points(key,checked,seeds)
    for d in table(DOC/'SENSITIVITY.csv'):
        name=d['variant'];other={'b':'shift','pair':'pair_shift','local':'local_shift','half_open':'half_shift','even':'even_shift','test':'changed'}[name]
        s,t=(trial_at(d,k)['trace']for k in (name,other))
        for k in ['pre','post']:assert int(d[k])==int(s[k]!=t[k])
        eq(fmean(abs(x[2]-y[2])for x,y in zip(s['menu'],t['menu']))/1000,d['quote'])
    rec=get('recheck.json')
    assert rec['lock']==lockid and rec['stats']['blind']==4
    for v in rec['records']:
        for method in ('test','prices'):
            k=f"replay/{v['key']}-{method}.gz";assert digest(OUT/k)==v[method]
            z=get(k)['details']
            if z['tree']:prove(z,ARM,True)
    for tag in ('clean','probe','e1','e2'):
        d=OUT/'bin'/tag
        q=read(d/'pin.json')
        for f,s in q['generated'].items():assert digest(d/f)==s
        assert q['exe']==digest(d/'tree9.exe')
    for k,h in get('start.json')['deps'].items():assert digest(H/k)==h
    receipts=[read(p)for p in (OUT.parent/'jobs').glob('*.json')]
    # The interrupted parent sampled the Job before its kill-on-close finally block.
    fail=OUT.parent/'jobs/1798557150361684600.json'
    assert get('transport.json')['receipt']==digest(fail)
    assert [q for q in receipts if q['active']]==[read(fail)] and read(fail)['result']==1
    assert all(q['peak']<=q['limit'] and q['free']>72e9 and q['ram']>=4e9 for q in receipts)
    assert all(q['active']==0 for q in receipts if q['result']==0)
    assert not git('diff','--cached','--name-only')
    review=dict(lock=lockid,at=now(),head=HEAD,panels=c['groups'],bound=c['counters'],failures=c['failures'],sealed_negative=c['negatives'],
        split_test=get('self/e26415.json')['stats'],split_negative=get('self/e26415.json')['negative'],recheck=rec['stats'],arithmetic=checked,
        prior_jobs=dict(count=len(receipts),failed_runs=[j['args']for j in receipts if j['result']],peak=max(q['peak']for q in receipts),free=min(q['free']for q in receipts)),
        tables={p.name:digest(p) for p in DOC.glob('*.csv')},source=code(),cold=digest(OUT/'cold.json'),replay=digest(OUT/'recheck.json'))
    info(checked,review['prior_jobs'],save('review.json',review))
    for f in ('freeze','review'):export(f.upper()+'.json',(OUT/(f+'.json')).read_bytes())
if __name__=='__main__':cross()
