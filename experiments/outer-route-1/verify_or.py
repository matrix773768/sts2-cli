"""Read-only verification from receipts. No producer, planner, audit extractor or route_check report calls."""
from base_or import *
from collections import Counter,defaultdict
import csv,subprocess,numpy as np,math
def readrows(p):
    with p.open('r',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def compare(res,arm,data):
    x,y=arm.split('-')
    counts=Counter((data[x,s],data[y,s]) for s in res)
    n=len(res)
    pos=counts[1,0];neg=counts[0,1];ties=n-pos-neg
    v=np.array([-1,0,1])
    c=np.array([neg,ties,pos])
    good=c!=0
    draw=np.random.default_rng(20261219).multinomial(n,c[good]/n,size=20000)
    interval=np.percentile(draw@v[good]*100/n,[2.5,97.5])
    return pos,neg,100*(pos-neg)/n,interval
def check_binary(root,ids,data):
    for metric,values in data.items():
        a=readrows(root/(metric+'.csv'))
        assert list(map(int,(r['world'] for r in a)))==ids
        assert {(k,int(r['world'])):int(r[k]) for r in a for k in ARMS}==values
        item=load(root/(metric+'.json'))
        assert item['complete9']==item['assigned']==len(ids)
        assert item['complete9_pairs']==item['pairs']
        for pair,x in item['pairs'].items():
            p,m,d,ci=compare(ids,pair,values)
            assert p==x['rescues'] and m==x['losses'] and np.allclose(x['bootstrap95_pp'],ci)
            assert np.allclose(x['diff_pp'],d) and np.allclose(x['roster_pp'],[d,d])
        raw=subprocess.check_output([sys.executable,'-B','-X','utf8',D/'route_check.py',root/'roster.csv',root/(metric+'.csv')])
        assert orjson.loads(raw)==item
    for r in readrows(root/'outcomes.csv'):
        k=r['arm'];i=r['act']
        assert sum(data['clear'+i][k,s] for s in ids)==int(r['clear'])
        assert sum(data['reach'+i][k,s] for s in ids)==int(r['reached'])
    for r in readrows(root/'boss_pairs.csv'):
        x,y=r['pair'].split('-');i=r['act']
        c=data['clear'+i];g=data['reach'+i]
        assert sum(c[x,s]-c[y,s] for s in ids)==int(r['net'])
        assert sum(c[x,s]*(1-g[y,s]) for s in ids)==int(r['a_only_win'])
        assert sum(c[y,s]*(1-g[x,s]) for s in ids)==int(r['b_only_win'])
def validate_direct(a):
    w=a['world']; ms=a['proof']['boundary']['milestones']
    assert a['verified'] and a['verification']=='FULL'
    assert a['proof']['actual'] and a['proof']['outside']
    assert a['proof']['boundary']['death']==(a['status']=='Death')
    assert ms==w['act2_milestones']
    assert w['steps']==len(w['tape'])
    assert w['world']==a['seed']
    counts=Counter()
    for k in ('b','c'):
        c=a['proof']['counts']
        assert c.get(k+'_submitted',0)==c.get(k+'_passed',0)
        counts[k]=c.get(k+'_passed',0)
    out={}
    for act in (1,2):
        marks=[j for j in w['od_entries'] if j['act']==act]
        f=[j for j in w['settled'] if j['boss']==act and j['room']=='Boss']
        assert len(f)<=len(marks)<=1
        clear=bool(ms['boss'+str(act)])
        if f:assert bool(f[0]['win'])==clear
        if clear:assert marks
        if marks:
            m,=marks
            assert w['tape'][m['step']]==m['edge'] and m['ascension']==10
            if f:assert m['target']==[f[0]['enc'],'Boss',act] and f[0]['entry_step']==m['step']+1
        out['clear'+str(act)]=int(clear)
        out['reach'+str(act)]=len(marks)
    assert (a['status']=='Boss2Clear')==bool(out['clear2'])
    assert out['clear2']<=out['reach2']<=out['clear1']<=out['reach1']
    controls={v['step']:v for v in a['model_requests']}
    for r in w['rows']:
        d=r['ov'];p=r['ov_pre'];n=w['tape'][r['step']]
        assert n==r['action'] and n!=r['mask']
        b=d['base']
        if n!=b:
            assert a['arm']!='L' and d['kind'] in ('route','rest')
            if a['arm']=='C':assert d['kind']=='rest'
        if d['kind']=='rest' and a['arm'] in ('C','G'):
            expected=b
            opts=d['candidates']
            if p['hp']!=p['max'] and len(opts)==2 and all(z['projection'] for z in opts):
                ids=[z['id'] for z in opts]
                if ids==[i for i in range(len(r['menu'])) if i!=r['mask']]:
                    need=p['hp']*100<p['max']*(76 if p['act']==1 else 75)
                    scores=[int((z['projection']['hp']>p['hp'])==need) for z in opts]
                    if max(scores)>scores[ids.index(b)]:expected=ids[scores.index(max(scores))]
            assert n==expected
        if r['step'] in controls:
            v=controls[r['step']]
            assert v['choice']==n and v['base']==b
            if v['reason']=='planned':
                opts=d['candidates']
                assert v['choice']==max(zip(v['scores'],opts),key=lambda x:(x[0],x[1]['id']==b,-x[1]['id']))[1]['id']
        if r['menu'][n].startswith('RestOption'):
            counts['camp']+=1
            if d['kind']=='rest':counts['projected']+=1
    counts['battles']=len(w['settled'])
    counts['hard']=len(w['hard'])
    return out,counts
def review(root,role):
    cfg=load(U/'lock.json')
    assigned=cfg['seeds'] if role=='confirm' else load(U/'reservation.json')['roles']['pilot']
    p=readrows(root/'receipts.csv')
    data=defaultdict(dict);count=Counter()
    entries={(int(r['world']),r['arm'],int(r['act'])):r for r in readrows(root/'entries.csv')}
    seen=set()
    for row in p:
        s,k=int(row['world']),row['arm']
        assert (s,k) not in seen
        seen.add((s,k))
        f=U/role/f'{s}-{k}.gz'
        assert digest(f)==row['sha256']
        a=load(f)
        assert a['seed']==s and a['arm']==k and a['signature']==row['signature']
        binary,tally=validate_direct(a)
        for key,n in binary.items():data[key][k,s]=n
        count.update(tally)
        for m in a['world']['od_entries']:
            r=entries.pop((s,k,m['act']))
            assert r['receipt']==row['sha256'] and r['boundary']==sig(m)
            assert r['enemy']==m['boss'] and int(r['hp'])==m['hp'] and int(r['cap'])==m['max']
            assert int(r['up'])==sum(z['level']>0 for _,z in m['deck'])
            assert sig(a['world']['tape'][:m['step']+1])==r['tape']
            count['boss_entries']+=1
    assert not entries and seen=={(s,k) for s in assigned for k in ARMS}
    assert len(p)==len(assigned)*9
    assert count['camp']==sum(int(r['camp_choices']) for r in readrows(root/'per_world_act.csv'))
    check_binary(root,assigned,data)
    assert not readrows(root/'missing.csv')
    return dict(totals=dict(count),assigned=len(assigned),settled=len(seen),unknown=0)
def provenance():
    cfg=load(U/'lock.json');fix=load(U/'repair.json')
    assert fix['lock']==digest(U/'lock.json') and fix['code']==digest(D/'repair_or.py')
    for k,h in cfg['code'].items():assert digest(D/k)==h,k
    for k,h in cfg['hashes'].items():assert digest(U/k)==h,k
    for k,h in fix['preserved'].items():assert digest(U/'confirm'/k)==h,k
    for k,h in fix['incidents'].items():assert digest(U/'incidents'/k)==h,k
    for v in ['checked','parity','reverse']:
        dst='confirm' if v=='reverse' else 'control'
        rows=load(U/(v+'.json'))['rows']
        assert len(rows)==(27 if v=='reverse' else 4)
        for s,k,h,*_ in rows:
            p=U/v/f'{s}-{k}.gz'
            assert digest(p)==h
            a=load(p);b=load(U/dst/p.name)
            assert a['signature']==b['signature'] and a['status']==b['status']
            assert a['world']['tape']==b['world']['tape'] and a['model_requests']==b['model_requests']
            assert a['world']['od_entries']==b['world']['od_entries']
    order=load(U/'confirm.json')['rows']
    for i,s in enumerate(cfg['seeds']):
        arms=ARMS[i%9:]+ARMS[:i%9]
        if (i//9)%2:arms=arms[::-1]
        assert [(j[0],j[1]) for j in order[i*9:i*9+9]]==[(s,k) for k in arms]
    reverse=[(s,k) for s,k,*_ in load(U/'reverse.json')['rows']]
    assert reverse==[(a[0],a[1]) for i in cfg['reverse'] for a in reversed(order[i*9:i*9+9])]
    assert digest(Y/'closed.json')==T['prior'] and digest(Y/'stop-after-deploy.json')==load(U/'identity.json')['stop']
    assert not (U.parents[1]/'outer-learn-1').exists()
    for line in (D/'SHA256SUMS').read_text().splitlines():
        h,f=line.split('  ')
        assert digest(D/f)==h
    prior=readrows(P/'results/exclude.csv');now=readrows(L/'exclude.csv')
    assert len(now)==2064 and len(prior)==2088
    for key in ('seed','canon','master','low32'):
        assert len(set(x[key] for x in now))==2064
        assert {x[key] for x in now}.isdisjoint(x[key] for x in prior)
    for name in ['initial','updated']:
        assert load(L/(name+'.json.gz'))==load(U/(name+'.json'))
    assert load(L/'lock.json')==cfg
    assert not any(x['resolved']!='1' for x in readrows(L/'incidents.csv'))
    return dict(rollover=0,preserved=len(fix['preserved']),parity=4,reverse=len(reverse),excluded=len(now),
                input=digest(U/'lock.json'),prior=digest(Y/'closed.json'))
if __name__=='__main__':
    if sys.argv[1]=='measure':print(review(next(U.glob('smoke*')),'measure'))
    else:
        result=review(L,'confirm')
        result.update(provenance())
        print(result,elapsed())
        if sys.argv[1]=='publish':put(L/'review.json',result)
