"""Use the immutable RP7 query/proof chain. Only the copy passed to the HP guard changes."""
from domain8 import *
import rp_query7 as q7
from rp_query7 import *
from rp_build8 import STAGE as ST8, PROTOCOL as HIGH
from rp_register7 import fast
from rp_batch7 import enemies,task,actions,locations
from rp_plan8 import OLDOUT
from functools import lru_cache
import itertools,zlib

OLD_CROSS=q7.cross
def cross8(root,q):
    if 'rp8' not in q:
        assert 'rp8' not in root
        return OLD_CROSS(root,q)
    assert root['rp8']==q['rp8']==HIGH and q['hp']=='full' and q['rp5_no_manual']
    assert 0<root['source']['max']<999 and root['entry_hp']==999
    # Compare to a temporary expected source. bind() still checks the genuine post-pick inventory.
    OLD_CROSS(dict(root,source=dict(root['source'],max=999)),q)
q7.cross=cross8

def request(u,t,j,k,h):
    q,a=makeq(u,t['moves'][j],t['enemy'],'full',t['tag'],k)
    assert h in ('H','N')
    if h=='H':
        q['rp8']=HIGH
    return q,a

def play8(u,t,j,k,h):
    q,a=request(u,t,j,k,h)
    x=run(worker(ST8),u,q,a)
    x['label']=audit(u,t['moves'][j],q,a,x['proof'],x['offers'])
    return dict(a=j,k=k,h=h,**x)

def compact(u,t,x):
    l=x['label']
    p=x['proof']
    root=p['entry']
    before=root['entered']
    after=p['after']
    def charges(s):
        return int(any(k=='LizardTail' and n==0 and active for k,n,active in s['native_counters']))+s['potions'].count('FairyInABottle')
    assert l['start']==(999 if x['h']=='H' else u['start']['max'])
    assert l['net']==l['start']-l['end'] and int(l['end']>0)==l['won']
    assert p['fight']['after']==p['actual_proof']['after']
    return dict(a=x['a'],k=x['k'],h=x['h'],**l,proof=sig(p),play=x['play'],verify=x['verify'],
        wall=x['wall'],cap=before['max'],after_max=after['max'],revive=charges(before)>charges(after),
        cache=sig([x['h'],sig(u),p['query'],l['actor'],ST8]))

def compare(n,h):
    a,b=(x['proof'] for x in [n,h])
    assert a['query']|dict(rp8=HIGH)==b['query']
    r,s=a['entry'],b['entry']
    for key in ('source','rp6','rp7','encounter','room'):
        assert r[key]==s[key],key
    aa,bb=r['entered'],s['entered']
    changed=[k for k in aa if aa[k]!=bb[k] and k not in ('hp','max')]
    pre,post=r['initial'],s['initial']
    board=[k for k in pre['board'] if pre['board'][k]!=post['board'][k] and k not in ('hp','max')]
    keys=[k for k in pre if k!='board' and pre[k]!=post[k]]
    i=next((i for i,(p,q) in enumerate(zip(a['actions'],b['actions'])) if p!=q),None)
    return dict(a=n['a'],k=n['k'],entered=changed,board=board,initial=keys,first=i,
                pair=None if i is None else [z['fight']['actions'][i][:3] for z in [a,b]])

@lru_cache(1)
def prior_index():
    f=SEVENTH/'inventory.json.gz'
    assert sha(f)==read(SEVENTH/'closed.json')['inventory']
    return fast(f)

def prior(path):
    assert prior_index()[path.relative_to(SEVENTH).as_posix()]==[path.stat().st_size,sha(path)]
    return fast(path)

@lru_cache(256)
def library(s):
    d=LIB/f'{s}.json.gz'
    entry=fast(d) if d.exists() else prior(SEVENTH/'library'/d.name)
    return {u['id']:u for u in entry['problems']}

def find(name):
    return library(int(name.split('-')[0]))[name]
