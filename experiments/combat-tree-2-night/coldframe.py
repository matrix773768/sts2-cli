"""Replay commands in separate observers. The evaluators and search workers do not run here."""
from tnenv import *
from contextlib import closing
from collections import Counter
from cohort import fresh
def receipt(r,rec):
    if 'room'not in r['prefix']:return dict(r['prefix'])
    p=r['prefix']
    return dict(seed=p['seed'],prefix=p['prefix'],init=True)
def prior(frame):
    seq=frame.pop('history');life=frame.pop('revivals')
    owned=dict(frame['board']['relics'])
    take=[(v,k+1==len(seq)or seq[k+1]is None)for k,v in enumerate(seq)if v is not None]
    if 'Wuppy'in owned:frame['wuppy']=frame['pet']
    if 'TuningFork'in owned:
        frame['prior_skills']=sum(1 for v,_ in take if v[3]and v[-1]and v[-1][1]=='Skill')
    if 'Pendulum'in owned:frame['prior_turns']=sum(v[0]for v,end in take if end and v[1])
    if 'JossPaper'in owned:frame['prior_exhaust']=sum(v[4]for v,end in take if end and v[2])
    if 'LizardTail'in owned:
        deaths=[(p,q)for p,q in life if any(t==0 or u==0 for t,u in q)]
        assert len(deaths)<=1 and all('FairyInABottle'not in p and any(t==0 and u>0 for t,u in q)for p,q in deaths)
        frame['tail_armed']=1-len(deaths)
def payment(events):
    return sum(max(0,int(before)-int(after))for before,after in events)
def audit(rec,initial,frames,actor=False):
    assert frames[0]==initial
    assert len(frames)>1
    cost=[payment(f['paid'])for f in frames[1:]]
    end=frames[-1]
    assert sum(cost)==rec['paid'] and end.get('settled')==rec['settled'] and bool(rec['won'])==bool(rec['settled'])
    inds=[f['index']for f in frames[1:]]
    seen=[f['detail'][i]for f,i in zip(frames[:-1],inds,strict=True)]
    row=dict(commands=len(inds),paid=sum(cost),wins=int(rec['won']),drink=sum(s.startswith('DrinkPotion')for s in seen),
       decisions=0,debit=0,post=0,surcharge=0,interior=0,edges=0,achieved=1)
    if actor:
        assert inds==rec['tape']and cost==rec['fees']and [sha(raw(f))for f in frames]==rec['projection']
        assert row['drink']==rec['drink']
        return row
    path=rec['steps']
    assert rec['initial']['state']==path[0]['s'] and len(path)==len(cost)
    for j,t in enumerate(path):
        assert t['index']==inds[j] and t['frame']==frames[j+1]and cost[j]==t['paid']and seen[j]==t['detail']
        assert 0<t['num']<=t['den']and t['a']in t['choices']
        assert frames[j]['board']['hp']==t['s'][123] and frames[j]['board']['turn']==t['turn']
        row['edges']+=t['num']!=t['den']
    z=0;row['decisions']=len(rec['calls'])
    for req in rec['calls']:
        d=req['d'];i=d['j'];assert req['index']==z and d['length']>0 and not d['sampled']
        items=req['offers']
        assert len(items)==d['m'] and items[i][:4]==[0,i,d['word'],d['length']]
        assert items[i][-1]==d['quote']<=min(x[-1]for x in items)+1
        start=z;z+=d['length']
        assert bytes(t['a']for t in path[start:z])==d['word'].to_bytes(z-start,'little')
        for k in range(start,z-1):
            assert path[k]['num']==path[k]['den'] and 'post'not in path[k]
            assert frames[k+1]['board']['turn']==frames[k]['board']['turn'] and not frames[k+1]['board']['choice']
            row['interior']+=1
        post=path[z-1].get('post',0)
        surcharge=128*int(z==len(path) and not rec['won'])
        assert sum(cost[start:z])==d['fee']+post-surcharge
        row['post']+=post;row['surcharge']+=surcharge;row['debit']+=d['fee']
    assert z==len(cost) and row['paid']==row['debit']+row['post']-row['surcharge']
    return row
def batches(group):
    if group=='dev':
        f=fresh();spec=get('across/lock.json')
        for k in spec['keys']:
            for a in spec['arms']:yield 'across',f[k],a,f'across/{k}-{a}.gz'
        for a in ['Leaf','Tree','Long','Power']:
            yield 'tf1',f['31_5'],a,f'tf1/v36-31_5-{a}.gz'
            yield 'lease',f['21_7'],a,f'lease/21_7-{a}.gz'
        yield 'fix',f['4_10'],'J58','joint-fix/4_10-J58.gz'
        for p in sorted((OUT/'quick2').glob('5_8-*.gz')):yield 'quick2',f['5_8'],get(p)['arm'],p
        for p in sorted((OUT/'natural-price').glob('*.gz')):yield 'natural-price',f[p.stem],'P',p
    if group=='north':
        f=fresh(range(32,48));spec=get('north/lock.json')
        for k in spec['keys']:
            if k in spec['quarantine']:continue
            for a in ['P',*spec['arms']]:
                for name in ['north','north/repeat']:
                    p=f'{name}/{k}-{a}.gz'
                    if (OUT/p).is_file():yield name,f[k],a,p
def verify(group='dev'):
    guard()
    from hardships import env
    env()
    from life8 import Life
    from gates8 import Probe
    rows=[];counts=Counter();failed=Counter()
    with closing(Probe('g3'))as observer,closing(Life())as live:
        for label,r,a,p in batches(group):
            rec=get(p)
            if not rec['ok']:failed[label]+=1;continue
            actor=a=='P'
            cmd=rec['tape']if actor else [t['index']for t in rec['steps']]
            f=receipt(r,rec)
            out=observer(**f,actions=cmd)
            if actor:
                q=audit(rec,r['frame'],out,True)
            else:
                extra=live(**f,actions=cmd,history=True)
                prior(extra[0])
                assert len(out)==len(extra)
                for x,y in zip(out,extra,strict=True):
                    assert x=={k:v for k,v in y.items()if k in x} and set(y)-set(x)<={'wuppy','pet','prior_turns','prior_exhaust','prior_skills','tail_armed'},(p,set(x)^set(y))
                q=audit(rec,r['frame']|rec['facts'],extra)
            rows.append(dict(source=label,arm=a,key=r['key'],**q))
            counts.update(q)
    assert rows
    print(len(rows),counts,failed,flush=True)
    table('COLD-'+group.upper()+'.csv',rows)
    save('cold/frames-'+group+'.json',dict(group=group,src=pin(HOME/'coldframe.py'),records=len(rows),counts=counts,unpaired=failed))
if __name__=='__main__':verify(*sys.argv[1:])
