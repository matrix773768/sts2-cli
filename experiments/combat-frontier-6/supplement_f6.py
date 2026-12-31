"""Post-freeze tabulation and consistency tests. Does not import the scoring model."""
from review_f6 import *
import random,orjson
def load(p):return orjson.loads(gzip.decompress(p.read_bytes()))
def evaluate():
    match=table('MATCH')
    without=next(t['donor']for t in match if t['id']=='w1592Boss')
    rest=[int(r['Nhp'])-int(r['Chp'])for r in match if r['donor']!=without]
    assert len(rest)==53 and sum(rest)==70
    assert sum(int(v['Ndrink'])-int(v['Cdrink'])for v in match)==1
    # Check paired bootstrap endpoints on the reloaded, exported data.
    for label in ('all','hard','regular'):
        donors=collections.defaultdict(list)
        for v in match:
            if label!='all'and bool(int(v['hard']))!=(label=='hard'):continue
            donors[v['donor']].append(int(v['Nhp'])-int(v['Chp']))
        rnd=random.Random(683721);groups=list(donors.values())
        z=sorted(st.mean(x for one in rnd.choices(groups,k=len(groups))for x in one)for _ in range(10000))
        q=next(r for r in table('EFFECT')if r['group']==label and r['arm']=='N'and r['vs']=='C')
        for k,j,u in [('low',249,.975),('high',9749,.025)]:
            assert abs(z[j]*(1-u)+z[j+1]*u-float(q[k]))<1e-10
    c=collections.Counter()
    for v in match:
        a,b=[load(W/'test'/k/(v['id']+'.gz'))['result']['world']for k in 'NL']
        assert a['tape']==b['tape']
        for l,h in zip(a['search_log'],b['search_log'],strict=True):
            r,s=l['f6'],h['f6']
            assert r.get('keys')==s.get('keys')and r.get('offer')==s.get('offer')
            assert r['commit']==s['commit']
            if 'price'not in r:continue
            c['priced']+=1
            for p,q in zip(r['price']['evidence'],s['price']['evidence'],strict=True):
                changed=False
                for x,y in zip(p,q,strict=True):
                    assert {k:v for k,v in x.items()if k!='score'}=={k:v for k,v in y.items()if k!='score'}
                    c['observations']+=1
                    if x['score']!=y['score']:
                        assert x['terminal']!=None and x['c']!=None
                        c['late']+=1;changed=True
                if changed:c['paths']+=1
    print('late comparison',dict(c),flush=True)
    # Recreate all terminal price tables, including the 5,211 restored rows.
    def key(r):return (r['id'],int(r['j']),r['word']if 'word'in r else r['path'])
    index={key(r):r for r in table('REST')+[r for r in table('U')if r['dataset']=='roots']}
    assert len(index)==sum(int(r['J'])for r in table('BROAD')if r['test']=='1')+3==6756
    terms={(r['id'],int(r['j']),int(r['test'])):r for r in table('BROAD')}
    seen=0
    for file in sorted((W/'roots/J').glob('*.gz')):
        a,b=[load(W/h/'J'/file.name)['result']['world']for h in ('roots','rest')]
        for l,h in zip(a['search_log'],b['search_log'],strict=True):
            if 'offline'not in l['f6']:continue
            j=l['step'];left=[];right=[];f=l['f6']
            for y in (l['f6'],h['f6']):
                assert y['offer']['offline']['keys']==f['offer']['offline']['keys']
                for path,seq in zip(y['offer']['offline']['joint'],y['offline'],strict=True):
                    p='.'.join(map(str,path))
                    v=index.pop((file.stem,j,p))
                    assert len(seq)==24 and all(x['tape'][:len(path)]==path for x in seq)
                    assert sum(x['hp']for x in seq[:8])==float(v['train'])*8
                    assert sum(x['hp']for x in seq[8:])==float(v['test'])*16
                    assert sum(x['won']for x in seq[8:])==int(v['wins'])
                    seen+=24
            for i in range(2):
                z=terms.pop((file.stem,j,i))
                assert float(z['delta'])==float(z['gain'])-float(z['lost'])+float(z['missO'])-float(z['missN'])
    assert not index and not terms
    print('checked HP returns',seen,flush=True)
    if (D/'TRANSFER.csv').exists():
        q=table('TRANSFER');assert len(q)==128 and len(set(r['key']for r in q))==128
        for row in q:
            for k in 'CN':
                z=load(W/'tail'/row['id']/(k+row['k']+'.gz'))
                assert z['offline']['resalt_key']==int(row['key'])
                assert z['result']['world']['settled'][0]['hp']==int(row[k])
        a=[int(r['N'])-int(r['C'])for r in q if r['id']=='w0952Elite']
        assert (min(a),max(a),sum(a))==(8,10,144)
        print('paired F5',len(q))
if __name__=='__main__':evaluate()
