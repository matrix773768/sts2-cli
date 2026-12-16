"""Second reader, no research-runtime or strategy imports. Inspect original receipts, reconstruct key pairs and HP."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from collections import Counter
import orjson,gzip,itertools,os,gc
REPO=Path(__file__).resolve().parents[2]
ASSETS=REPO.parent/'sts2-assets'
ROOT=ASSETS/'experiment-logs/outer-replay-12/night-v3'
def digest(x):
    return sha256(orjson.dumps(x,option=orjson.OPT_SORT_KEYS)).hexdigest()
def load(path):
    if type(path)==dict:
        p=ASSETS/path['path']
        assert p.resolve().is_relative_to(ASSETS)
        blob=p.read_bytes()
        assert len(blob)==path['bytes'] and sha256(blob).hexdigest()==path['sha256']
    else:
        p=ROOT/path
        blob=p.read_bytes()
    return orjson.loads(gzip.decompress(blob) if p.suffix=='.gz' else blob)
@lru_cache(24)
def family(s,g):
    return {u['id']:u for u in load(f'library/{g}/{s}.json.gz')['db']}
def root(id):
    s,g,_=id.split('_',2)
    return family(s,g)[id]
def rebuild(u,moves):
    v=dict(u['start'])
    deck=v['deck'].copy();uids=v['instances'].copy()
    for m,choice in zip(u['menus'],moves,strict=True):
        assert 0<=choice<=3 and len(m['options'])==4
        o=m['options'][choice]
        if choice==3:assert o['stored'] is None
        else:
            assert o['stored']['kind']==m['offers'][choice][0]
            deck.append(o['stored']);uids.append(o['uid'])
    return dict(v,deck=deck,instances=uids)
def keys(t,k):
    b=['risk7',t['tag'],t['seed'],t['enemy'],k]
    return int(digest(b+['engine'])[:16],16),int(digest(b+['actor'])[:16],16)%2100000000+12345
def read_one(arg):
    f,expected,target=arg
    if f['path'].endswith('.missing'):
        msg=load(f)
        z=load(msg['partial'])
        assert z['cfg']['task']==expected and len(z['partial'])==msg['n']
        assert z['error'] and target['partial']==msg['n']
        return [None,msg['n'],msg['reason']]
    d=load(f)
    b=load(d['payload'])
    t=d['t'];cfg=b['cfg'];u=root(t['id'])
    assert t==cfg['task']==expected and target['task']==digest(t)
    assert t['arms']=='N' and cfg['input']==digest(u) and digest(cfg)==d['config']
    assert cfg['N']=='risk-7-v1' and len(t['moves'])==4 and len(d['rows'])==4*t['n']
    assert t['seed']==u['seed'] and cfg['constructs']==[digest(rebuild(u,p)) for p in t['moves']]
    out=[];counts=Counter();hashes=[]
    for index,(z,row) in enumerate(zip(b['records'],d['rows'],strict=True)):
        j,k=divmod(index,t['n'])
        assert (j,k,'N')==(z['a'],z['k'],z['h'])==(row['a'],row['k'],row['h'])
        m=t['moves'][j];proof=z['proof'];q=proof['query'];x=proof['actual_proof'];fight=proof['fight']
        e=proof['entry']
        key,actor=keys(t,k)
        assert str(key)==row['key'] and actor==row['actor']
        assert q['key']==key==e['rp7']['key'] and q['rp7']==e['rp7']['protocol']=='risk-7-v1'
        assert q['hp']=='full' and 'rp8' not in q and e['rp7']['no_manual'] and q['rp5_no_manual']
        assert proof['verified'] and not proof['invalid'] and proof['seed']==u['seed']
        assert q['prefix']==u['tape'][:u['step']] and q['act7']==u['act']
        assert q['enc']==e['encounter']==t['enemy']==fight['enc']
        origin=rebuild(u,m)
        assert all(origin[k0]==value for k0,value in e['source'].items())
        assert all(u['start'][k0]==value for k0,value in e['rp6']['base'].items())
        slot=len(u['start']['deck'])
        for a,r,l in zip(m,e['rp6']['audit'],u['menus'],strict=True):
            assert (r['step'],r['pick'],r['slot'])==(l['step'],a,slot if a<3 else None)
            slot+=int(a<3)
        assert e==x['outer_root'] and proof['after']==x['outer_after']
        assert x['actions']==[v[2] for v in fight['actions']] and x['win']==fight['win'] and x['hp']==fight['hp']
        assert x['after']==fight['after'] and x['entry']==fight['entry']==e['initial']['board']['hp']
        assert e['entry_hp']==u['start']['max']
        won=int(bool(x['win']))
        end=x['hp'] if won else 0
        net=e['entry_hp']-end
        assert won==row['won'] and end==row['end'] and net==row['net']
        assert digest(proof)==row['proof']
        assert all(row[key0]==val for key0,val in z['label'].items())
        for code in ('B','C'):
            samples=[v for h in proof['conditional_'+code] for v in h['samples']]
            passed=sum(bool(v.get('verified')) for v in samples)
            assert passed==row['counts'].get(code.lower()+'_verified',0)
            counts[code]+=passed
        out.append([net,1-won])
        hashes.append((row['key'],actor,row['cache'],row['proof']))
    assert digest(hashes)==target['digest'] and len(out)==target['counts']['battles']
    assert all(counts[k]==target['counts'][k] for k in ('B','C'))
    return [out,counts['B'],counts['C']]
def chunk(args):
    gc.disable()
    return [read_one(s) for s in args]
def tasks(g):
    z=load('batches/'+g+'.json.gz')
    assert z['complete']
    panel=load(z['lock'])
    assert z['lock']['path'].endswith('/design/'+g+'-questions.json.gz') and panel['phase']==g
    spec=panel['tasks']
    assert len(set(map(digest,spec)))==len(spec)
    return list(zip(z['refs'],spec,z['audit'],strict=True))
def registered(groups):
    old=load('design/prior.json.gz')
    engines=set(old['keys']);actors=set(old['actors'])
    for g in groups:
        panel=load('design/'+g+'-questions.json.gz')
        lookup={(q['id'],q['enemy'],q['k']):(q['key'],q['actor']) for q in panel['keys']}
        assert len(lookup)==len(panel['keys'])
        for h,a in lookup.values():
            assert h not in engines and a not in actors
            engines.add(h);actors.add(a)
        moves={}
        for t in panel['tasks']:
            assert t['g']==g
            for i in range(t['n']):
                k,a=keys(t,i)
                assert (str(k),a)==lookup[t['id'],t['enemy'],i]
            moves.setdefault((t['id'],t['enemy']),[]).extend(t['moves'])
        assert len(moves)==len(panel['questions'])
        for z in moves.values():
            depth=3 if g in ('TA','TB') else 1
            assert z==[list(p) for p in itertools.product(range(4),repeat=depth)]
    return len(engines)-len(old['keys'])
if __name__=='__main__':
    assert __debug__
    print(registered(['PN','PO']))
    for g in ('PN','PO'):
        for t in tasks(g)[:6]:
            print(g,read_one(t)[0][:1])
