"""Independent arithmetic and evidence checks. No combat imports. All assertions read-only."""
from pathlib import Path
import csv,gzip,hashlib,json,statistics as st,sys,collections
X=Path(__file__).resolve().parent;R=X.parents[1];D=R/'docs'/X.name
W=R.parent/X.name;H=R.parent/'sts2-assets/experiment-logs'/X.name/'run01'
def get(f):
    data=f.read_bytes()
    return json.loads(gzip.decompress(data)if f.suffix=='.gz'else data)
def table(name):
    with (D/(name+'.csv')).open(encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def commitment(l):
    p=l.get('f6',l['f5'])['commit']
    for r in l['prefixes']:
        if 'event'in r:
            k=r['prefix']+[r['reveal_action']]
            assert len(p)<=len(k)or p[:len(k)]!=k,'overcommit'
    x=l.get('f6')
    if x and 'price'in x:
        vals=[]
        for a in x['price']['evidence']:
            if any('error'in r for r in a):vals.append(None);continue
            vals.append(st.fmean(r['score']for r in a))
        assert all(v==z or abs(v-z)<1e-10 for v,z in zip(vals,x['price']['values'],strict=True))
        best=max((i for i,v in enumerate(vals)if v!=None),key=lambda k:vals[k],default=0)
        sel=best if vals[0]!=None and vals[best]-vals[0]>1 else 0
        assert x['pick']==sel and x['offer']['words'][sel]==p
    return p
def actions(z,frames):
    a=z['result']['world']
    head=(z.get('offline')or {}).get('audit_force',[])[:]
    for l in a['search_log']:
        assert l['step']==len(head)
        head+=commitment(l)
    assert a['tape']==head==[v['index']for v in frames[1:]]
    for i,(j,k,s)in enumerate(a['settled'][0]['actions']):
        assert i==j and k==head[i]and frames[i]['detail'][k]==s,'target'
    assert frames[-1]['settled']==a['settled'][0]['hp']
    return len(head)
def pin(frames):
    a,b=frames[2]['board'],frames[3]['board']
    assert a['top'] and a['top'][0]==b['hand'][0],'known top'
def negative():
    import copy
    out=[]
    for name in ('overcommit','target','known top'):
        mode='act'if name=='overcommit'else 'phase'if name=='target'else 'top'
        z=get(W/f'inspect/{mode}-None.gz');f=get(W/f'paired1/{mode}-native.gz')['frames']
        actions(z,f)
        a=z['result']['world']
        if mode=='act':a['search_log'][0]['f6']['commit'].append(a['tape'][7])
        if mode=='phase':
            r=a['settled'][0]['actions'][12]
            assert 'Some(0)'in r[2];r[2]=r[2].replace('Some(0)','Some(1)')
        if mode=='top':
            pin(f);f[2]['board']['top'][0]['kind']='DefendIronclad'
        try:pin(f)if mode=='top'else actions(z,f)
        except AssertionError as e:
            assert str(e)==name;out.append(name)
        else:raise AssertionError(name)
    assert len(out)==3
    print('rejected',out)
def joint():
    u={(r['id'],r['j'],r['test']):r for r in table('LOSS')if r['dataset']=='roots'}
    assert len(u)==538
    count=collections.Counter()
    for f in (W/'roots/J').glob('*.gz'):
        z=get(f)['result']['world'];count['roots']+=len(z['search_log'])
        for l in z['search_log']:
            d=l['f6']
            if 'offline'not in d:continue
            p=d['offer'];o=p['offline'];a=o['joint']
            assert len(set(o['keys']))==24 and o['old'][0]==l['f5']['commit']
            left=[a.index(x)for x in o['old']if x in a]
            right=[a.index(x)for k,x in enumerate(p['words'])if k==0 or d['price']['values'][k]!=None]
            chosen=right[0]if not d['shadow']else a.index(p['words'][d['shadow']])
            data=d['offline'];count['sim']+=len(data)*24
            assert len(a)==len(data)
            for seq,v in zip(a,data):
                assert len(v)==24 and all(h['tape'][:len(seq)]==seq for h in v)
            m=[st.mean(x['hp']for x in r[:8])for r in data]
            b=[max(s,key=m.__getitem__)for s in (left,right,left+right)]
            for t,v in enumerate([m,[st.mean(x['hp']for x in r[8:])for r in data]]):
                r=u[f.stem,str(l['step']),str(t)]
                x,y,k=map(v.__getitem__,b)
                assert [k-x,k-y,x-v[0],y-v[chosen],v[chosen]-v[0]]==[float(r[q])for q in ['gain','lost','oldMiss','newMiss','delta']]
            count['changed']+=int(bool(d['shadow']))
    assert count==dict(sim=37080,roots=290,changed=16)
    print('joint',count)
def full():
    pinset=get(D/'FROZEN.json')['plan']
    assert len(pinset['ids'])==55 and len(set(r['donor']for r in pinset['ids']))==28
    cases={r['id']:r for r in table('MATCH')}
    assert set(cases)=={r['id']for r in pinset['ids']}
    proofs={(r['id'],r['mode']):r for r in table('FULL')};assert len(proofs)==275
    count=collections.Counter()
    for id,r in cases.items():
        for mode in 'CANLW':
            proof=proofs[id,mode];file=proof['file']
            g=get(W/f'full/{file}/{id}.gz')
            assert g['native']['proof']['binding']['status']=='verified'
            count['distinct']+=int(file==mode)
            for folder in ('cold','test'):
                z=get(W/f'{folder}/{mode}/{id}.gz')
                n=actions(z,g['frames'])
                count[folder]+=n
                assert str(g['native']['settled'])==r[mode+'hp']
                assert str(int(g['native']['won']))==r[mode+'win']
                assert g['native']['drink']==int(r[mode+'drink']) and g['native']['discard']==int(r[mode+'discard'])
        y=get(W/f'test/T/{id}.gz')['control']
        assert y['proof']['binding']['status']=='verified'
        assert y['tape']==get(W/f'treeproof/T/{id}.gz')['tape']
        assert str(y['settled'])==r['Thp']
    for r in table('EFFECT'):
        group=r['group'];x=r['arm'];y=r['vs']
        subset=[u for u in cases.values()if group=='all'or group=='core'and int(u['first'])or group==u['cell']or
            group==('hard'if int(u['hard'])else 'regular')]
        d=[int(k[x+'hp'])-int(k[y+'hp'])for k in subset]
        w=[int(k[x+'win'])-int(k[y+'win'])for k in subset]
        assert len(d)==int(r['n'])and min(d)==int(r['worst'])and max(d)==int(r['best'])
        assert abs(st.mean(d)-float(r['delta']))<1e-12
        assert w.count(1)==int(r['rescues'])and w.count(-1)==int(r['lost'])
    old=W.parent/'combat-frontier-5'
    t=collections.Counter()
    for f in (W/'reset/R').glob('*.gz'):
        for p in [old/'paired/c'/f.name,W/'before/C'/f.name,f]:
            w=get(p)['result']['world']
            if p==f:
                t['roots']+=len(w['search_log']);t['moves']+=len(w['tape']);t['episodes']+=1
            terms=(w['tape'],w['settled'],[[l.get(k)for k in ('step','stats','scores','options','prefixes')]+[commitment(l)]for l in w['search_log']])
            if old in p.parents:ref=terms
            else:assert terms==ref
    assert t==dict(roots=290,moves=647,episodes=32)
    print('replays',count,'compat',t)
if __name__=='__main__':
    assert __debug__
    negative();joint()
    if 'local'not in sys.argv:full()
