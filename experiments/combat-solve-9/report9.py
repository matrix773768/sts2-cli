"""Rebuild matched DEV totals. Separate clock pairs, policy edits and realized outcomes."""
from common9 import *
import random,math
from statistics import mean,median
from fractions import Fraction as F
from collections import defaultdict,Counter
def interval(rows):
    by=defaultdict(list)
    for x in rows:by[x['donor']].append(x['saved'])
    draws=random.Random(9677)
    arr=list(by.values())
    obs=[(sum(a),len(a))for a in arr]
    values=[]
    for _ in range(10000):
        den=val=0
        for a,b in draws.choices(obs,k=len(obs)):
            val+=a;den+=b
        values.append(val/den)
    values.sort()
    return values[249],values[9749]
def trace(z):
    out=[]
    for turn,price,effect in zip(z['turns'],z['bills'],z['actions'],strict=True):
        out.append(str(turn)+' '+effect+(f' (-{price})' if price else ''))
    return ' / '.join(out)
def take(z):
    bids=z.get('quotes',[])
    if not bids:return {}
    return dict(quotes=len(bids),selected=sum(a['winner']!=a['anchor']for a in bids),
        candidates=sum(a['k']for a in bids),cross=sum(a['phase']!=a['chosen_phase']for a in bids),
        active=sum(not a['phase'] for a in bids),options=sum(a['tested'] for a in bids),
        phases=sum(len({v[4]for v in a['options']})>1 for a in bids),
        fit=sum(a['edits'] for a in bids),tries=sum(a['train'] for a in bids),
        nodes=sum(a['nodes']+a['more_nodes']for a in bids),
        penalty=sum(a['unfinished']+a['cut']for a in bids),joint=sum(a['joint']for a in bids),
        forecast=sum(t[:2]==[0,u['key']]for a,u in zip(bids,bids[1:])for t in a['map']),
        executed=sum(t==[0,u['key'],u['word'],u['size']]for a,u in zip(bids,bids[1:])for t in a['map']))
def vals(meta,order,z,ref,p):
    m=z['clock'];q=ref['clock']
    d=dict(**meta,arm=z['arm'],seq=order.index(z['arm']),base=ref['loss'],loss=z['loss'],
        saved=ref['loss']-z['loss'],death=int(z['death']),rdeath=int(ref['death']),potions=z['drink'],
        discard=z['discard'],different=int(z['tape']!=ref['tape']),elapsed=m['wall'],cpu=m['cpu'],
        relative=m['wall']/q['wall'],overP=m['wall']/p['clock']['wall'],actions=len(z['tape']))
    if z['arm']not in 'Pr':d.update(take(z))
    return d

def aggregate(rows,room,repeat):
    a=rows[0]['arm']
    changes=[x['saved'] for x in rows]
    alltimes=rows+repeat
    worst=max(alltimes,key=lambda t:t['overP'])
    f=lambda k:sum(z.get(k,0)for z in rows)
    result=dict(arm=a,room=room,count=len(rows),donors=len(set(x['donor']for x in rows)),base=f('base'),loss=f('loss'),
        saved=f('saved'),mean=mean(changes),better=sum(t>0 for t in changes),worse=sum(t<0 for t in changes),
        same=changes.count(0),different=f('different'),worst=min(changes),best=max(changes),deaths=f('death'),
        rescued=sum(row['rdeath']>row['death']for row in rows),lost=sum(row['rdeath']<row['death']for row in rows),
        potions=f('potions'),discard=f('discard'),ms=f('elapsed')/1e6,cpu_ms=f('cpu')/1e6,
        median_ms=median(x['elapsed']for x in rows)/1e6,max_ms=max(x['elapsed']for x in alltimes)/1e6,
        slowest=max(alltimes,key=lambda x:x['elapsed'])['rank'],max_ratio=worst['overP'],costly=worst['rank'],
        repeats=len(repeat),violations=sum(x['overP']>20 for x in alltimes))
    if a not in 'Pr':
        for col in ('quotes','selected','options','fit','nodes','tries','penalty','forecast','executed','joint','cross','phases','active'):
            result[col]=f(col)
    return result
def run(label,cold='cold'):
    lock=load(label+'/lock.json')
    reports=[];repeats=[];bad=[];traces=[];changes=[];arms=lock['arms']
    counts=Counter()
    hard={r['rank'] for r in csvread(LAB/'PANEL.csv')if r['group']=='hard'}
    small={r['rank']:r['free_status']for r in csvread(LAB/'MATCHED.csv')}
    for i,unit in enumerate(lock['sample'][1:],1):
        r=unit['rank']
        meta=dict(i=i,rank=r,room=unit['room'],donor=unit['donor'],enemy=unit['enemy'],old=small.get(r,''),
                  hard=int(r in hard))
        path=OUT/f'{label}/{i}.gz'
        data=load(path)
        assert data['key']==unit['key'] and set(data['results'])==set(arms)
        review=load(f'{cold}/{label}/{i}.gz')if cold!='live'else None
        if review:assert review['sha']==hashfile(path)and review['key']==unit['key']
        for wave in ('results','repeat'):
            if wave not in data:continue
            order=data['order']if wave=='results'else data['order'][::-1]
            for a,z in data[wave].items():
                if z.get('error') or (review and not review[wave][a]['ok']):
                    bad.append(dict(**meta,arm=a,phase=wave,error=z.get('error')or review[wave][a]['err']))
                    continue
                if review:
                    q=review[wave][a]
                    assert q['loss']==z['loss']and q['settled']==z['settled'] and q['count']==len(z['tape'])
                    z['actions']=q['effects']
                    counts['cold']+=1;counts['steps']+=q['count']
                    counts['renewed']+=q.get('calls',{}).get('computed',0)
                    counts['sides']+=int(bool(q.get('side')))
                    for v in q.get('diagnostics',[]):
                        n=v['n']
                        changes.append(dict(rank=r,arm=a,stage=v['stage'],predicted=v['fit']/n,
                            new1=v['rerun'][0]/n,new2=v['rerun'][1]/n))
                if a!='P':
                    assert z['full']['loss']==z['loss'] and z['bills']==z['paid'] and z['off']==0
                    assert [u for k in z['quotes']for u in k['path']]==z['codes']
                else:assert z['proof']
                row=vals(meta,order,z,data[wave]['r'],data[wave]['P'])
                if wave=='results':reports.append(row)
                else:
                    first=data['results'][a]
                    assert all(z[k]==first[k] for k in ('loss','death','tape','bills','hashes','drink'))
                    repeats.append(row)
            if review and wave=='results':
                old=data['results']['r']
                for a,z in data['results'].items():
                    if a in 'Pr' or z.get('error') or old.get('error')or 'actions'not in z or 'actions'not in old:continue
                    if z['tape']==old['tape']:continue
                    diff=next((k for k,(u,v)in enumerate(zip(z['tape'],old['tape']))if u!=v),None)
                    assert diff is not None and z['hashes'][:diff+1]==old['hashes'][:diff+1]
                    traces.append(dict(rank=r,room=unit['room'],arm=a,first=diff,saved=old['loss']-z['loss'],
                        base_loss=old['loss'],new_loss=z['loss'],r=trace(old),candidate=trace(z)))
    if bad:
        store(label+'/bad.json',bad);raise AssertionError((label,len(bad)))
    assert len(reports)==len(arms)*(len(lock['sample'])-1)
    result=[]
    for room in ['Normal','Weak','All','Hard','Open']:
        if room in ('Hard','Open') and label!='second':continue
        def keep(x):
            return room in ('All',x['room'])or room=='Hard'and x['hard']or room=='Open'and x['old']=='open'
        same=[x for x in reports if keep(x)]
        if not same:continue
        for a in arms:
            part=[x for x in same if x['arm']==a]
            rep=[x for x in repeats if keep(x)and x['arm']==a]
            agg=aggregate(part,room,rep)
            agg['relative_r']=agg['ms']/(sum(v['elapsed']for v in same if v['arm']=='r')/1e6)
            if lock['group']=='transfer':
                agg['lo'],agg['hi']=interval(part)
            result.append(agg)
            if room in ('Normal','All','Hard'):print(label,a,room,len(part),agg['saved'],agg['different'],round(agg['relative_r'],2),round(agg['max_ratio'],2))
    name=label.upper()
    for file,rows in [('PAIRS',reports),('REPEATS',repeats),('SUMMARY',result),('TRACES',traces),('SHIFT',changes)]:
        if rows:table(name+'-'+file+'.csv',rows)
    store(DOC/(name+'-LOCK.json'),(OUT/label/'lock.json').read_bytes())
    if (OUT/label/'one.json').exists():
        store(DOC/(name+'-ONE.json'),(OUT/label/'one.json').read_bytes())
    print('reader',counts)
if __name__=='__main__':run(*sys.argv[1:])
