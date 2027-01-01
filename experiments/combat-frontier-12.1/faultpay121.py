"""Local faults on raw feasible prefixes and observed paired columns."""
from fault121 import *
import labels121 as lab
from readpay121 import checkpaid
def precommit(v,cell,branch):
    return cell['first']['tape']
def meas(rows):
    return lab.joint_moments(rows)['delta']
def audit0():
    index=read(old.H/'index.json');aliases=rows(f.A/'SPLIT.csv')
    assert f.check_split()['aliases']==768
    owners={}
    for r in aliases:
        for k in ('aliases','donor','source','i'):
            who=k,r[k]
            if who in owners and owners[who]!=r['group']:raise ValueError('alias')
            owners[who]=r['group']
    h=defaultdict(set);registries={}
    for g in ('dev','train'):
        labels=sorted((audit.V/f'labels/{g}').glob('*'))
        for p in labels:
            item=read(p);r=item['r']
            assert index[r['id']]['split']==g
            for id in [r['root']]+[sig(v['m'])for v in item['rows'][0]['sides']]:h[id].add(g)
        for p in (audit.V/f'events/{g}').glob('*'):
            v=read(p)
            for u in v['full']['trail']:
                h[sig(u['b'])].add(g)
                for c in u['cuts']:h[sig(c[0])].add(g)
    for p in (old.W/'fixed').glob('*'):
        v=read(p)
        h[sig(v['q']['board'])].add('fixed')
    for p in (W/'rosters').glob('*.gz'):
        if p.stem not in ('train','dev','pilot','replicate','accept'):continue
        for r in read(p):
            for key in r['seeds']:
                if key in registries:raise ValueError('stream collision')
                registries[key]=[p.stem,r['root']]
    collisions={k:sorted(v)for k,v in h.items()if len(v)>1}
    print('public',len(h),len(collisions),'worlds',len(registries),flush=True)
    assert not collisions
    save(audit.V/'audit/split.gz',dict(registries=registries,h=len(h),collisions=collisions))
def attacks():
    check=Matrix();end=check.check
    data=[read(p)for p in sorted((W/'paid').glob('*/*.gz'))]
    v=next(r for r in data if r.get('total') and r['cost'][0]>0 and r['sides'][0]['pre'][0]>0 and r['result'][0][1]['attack'])
    z=v['sides'][0];r=v['r'];tab=z['supply']
    table=checkpaid(v)
    with closing(Probe('pr3'))as pr:
        native=pr(r['id'],r['prefix']+z['side'],depth=2,pay=True,fork=[r['step'],v['key']])
    wrong=clone(pay.compact,('for u in path for e in u', "for u in path if not u['pass']for e in u"),('assert b[\'hp\']-paid+heal==hp1,(events,hp1,b[\'hp\'])','pass'))
    end('A4 omit settlement',r['root'],pay.compact,wrong,lambda f:pay.minimum(f(native,z['uid']),v['d'][0])[1]['paid'],table['cost'][0],'gross after D')
    end('A4 double prefix',r['root'],pay.four,clone(pay.four,("parts(a['pre'][0]","parts(2*a['pre'][0]")),
        lambda f:f(v['sides'],v['offset'])['total'],table['total'],'total')
    short=dict(tab,trunc=1,leaves=tab['leaves'][:1])
    end('A4 truncation',r['root'],pay.minimum,clone(pay.minimum,("if tab['trunc']","if False ")),
        lambda f:f(short,0)[0],'truncated','incomplete tree')
    a=next((e,i)for e in data if e['status']=='flip'for i,(w,sol)in enumerate(e['result'])if w=='infeasible')
    y,i=a
    end('A4 empty',y['r']['root'],pay.minimum,clone(pay.minimum,("'infeasible'if","'proved'if")),
        lambda f:f(y['sides'][i//2]['supply'],y['d'][i%2])[0],'infeasible','empty set')
    d=next(v for p in (W/'double').glob('*')if type((v:=read(p))['cells'][-1])==dict and len(v['cells'][0]['branches'])>1)
    first=d['cells'][0]
    sample=next(x for x in first['branches']if x['options'][0][2]!=first['first']['tape'])
    end('A4 clairvoyant',d['r']['root'],precommit,clone(precommit,("cell['first']","branch['options'][0]"),("branch['options'][0]['tape']","branch['options'][0][2]")),
        lambda f:f(d,first,sample),first['first']['tape'],'D1 information set')
    # If all four arms were still the old maxBlock query, a damage-positive
    # root with a smaller maximum block would give a different result.
    zz=[read(p)for p in sorted((audit.V/'labels/dev').glob('*'))]
    for v in zz:
        q=v['r']['query'];a=v['rows'][0]['sides'][0]
        if q['op']=='maxDamage'and a['answer']['hit']and a['answer']['value']>0:
            t=a['data'];mx=max((row[1]for row in t['supply']['live']if row[0]>=6),default=None)
            if mx!=a['answer']['value']and v['est']['delta']and any(v['est']['delta']):break
    alt=clone(lab.answer,("op=q['op'];","op='maxDamage';"),("r[1]>=q['block']and r[2]>=q['reserve']","r[0]>=6"),("key=lambda r:r[0]","key=lambda r:r[1]"),("max(0,best[0])","best[1]"),("assert q['window']==1","pass"))
    end('A3 old fixed',v['r']['root'],lab.answer,alt,lambda fn:fn(q,t)['value'],a['answer']['value'],'damage not block')
    end('A3 pair sign',v['r']['root'],lab.joint_moments,clone(lab.joint_moments,('ans[0]-ans[1]','ans[1]-ans[0]')),
        lambda fn:fn(v['rows'])['delta'].tolist(),v['est']['delta'],'a minus b')
    obs=next(y for y in data if any(x.get('reason')=='A retired'for x in y['sides']))
    mis=next(x for x in obs['sides']if x.get('reason')=='A retired')
    end('A3 missing target',obs['r']['root'],lab.answer,clone(lab.answer,("False if why=='T'else None","False")),
        lambda fn:fn(q,mis)['hit'],None,'not applicable')
    save(audit.V/'fault/pay.gz',check.data)
    print(list(check.data))
if __name__=='__main__':attacks();audit0()
