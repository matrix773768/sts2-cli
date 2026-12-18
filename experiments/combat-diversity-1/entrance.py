"""Load every selected deck by exact source key. Never post-edit a combat board."""
from cd import *
from functools import lru_cache
from multiprocessing.util import Finalize
B=Z/'build'
def binary(name):
    if name=='witness':return open_pin(read(B/'witness2.json')['binary'])
    group='rep22_act2_proof' if name=='rep22_act2_proof' else 'rep22_act2_1'
    return open_pin(read(B/(group+'.json'))['bins'][name])
class Pipe:
    def __init__(self,name):
        self.p=subprocess.Popen([str(binary(name))],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        Finalize(None,self.close,exitpriority=22)
    def ask(self,msg):
        self.p.stdin.write(packed(msg)+b'\n');self.p.stdin.flush()
        line=self.p.stdout.readline()
        if not line:raise RuntimeError(('dead child',self.p.poll()))
        return orjson.loads(line)
    def close(self):
        self.p.stdin.close();self.p.stdout.close();assert self.p.wait(timeout=15)==0
@lru_cache(maxsize=3)
def block(nat,j):
    ref=read(Z/'stock.json')['refs'][j] if nat else read(Z/'roster.json')['parts'][j]
    x=load(ref)
    return (x if nat else x['rows']),ref
@lru_cache(maxsize=1)
def natural_map():
    return {r[0]:r for r in load(read(Z/'roster.json')['eligible'])}
def material(t):
    a=t['arm'];is_nat=a not in FOUR
    j,n=t['loc'];data,ref=block(is_nat,j);x=data[n]
    q=dict(standard=a!='original',seed=t['search'],key=t['key'])
    if is_nat:
        assert x['id']==t['i']==donor(x['seed'])
        u,_,_,h,h2,pack,flags,_=natural_map()[x['id']]
        q.update(origin=x['seed'],prefix=x['prefix'])
        if not q['standard']:q.update(seed=x['seed'],key=None)
        gold=x['public']['gold'];donors=[u]
    else:
        i,donors,arms=x;assert i==t['i'] and i!=2950
        h,h2,gold,q['codes'],pack=arms[a]
    return q,dict(assignment=t,source=ref,donors=donors,original_gold=gold,pairs=pack,canonical=h,ordered=h2),x
def validate(t,pre):
    q,m,x=material(t);first=pre.ask(q)
    assert 'failure' not in first,(t,first)
    p=first['entry'];a=first['fields'];b=first['opening'];cs=a['cards']
    assert a['act']==2 and a['floor']==p['floor']==31 and a['enc'][1:]==['Boss',2]
    assert sig(sorted(cs))==m['canonical'] and sig(cs)==m['ordered'],(t,cs,m['canonical'])
    if t['arm'] not in FOUR:
        assert p['deck']==x['public']['deck'],[k for k,(u,v) in enumerate(zip(p['deck'],x['public']['deck'])) if u!=v]
    if q['standard']:
        assert a['enc'][0]=='KAISER_CRAB_BOSS' and (p['hp'],p['max'],p['gold'],p['ascension'])==(64,80,99,10)
        assert p['potions']==[] and p['belt']==2 and p['relics']==[['BurningBlood',None]] and p['native_counters']==[['BurningBlood',None,True]],p['native_counters']
        assert p['instances']==[f'CardUid({j+1})' for j in range(len(cs))]
        assert (b['hp'],b['max_hp'],b['gold'])==(64,80,99)
    else:
        assert x['public']==p and x['opening']==b and x['encounter']==a['enc'][0]
    assert b['enemies'] and first['legal']
    return q,m,first
def test():
    safe();pre=Pipe('preflight');p=read(Z/'design.json')['pilot'];hashes={}
    assert 'failure' in pre.ask(dict(seed=3,key=10,standard=True,codes=[99999]))
    for t in p:
        q,m,f=validate(t,pre)
        if t['arm'] not in hashes:
            print(t['arm'],f['fields']['enc'],f['entry']['region'],len(f['entry']['deck']),len(f['opening']['hand']),flush=True)
        hashes.setdefault(t['arm'],[]).append(sig(f))
    print(put(Z/'pilot-open.json',dict(design=pin(Z/'design.json'),roots=hashes,invalid='rejected')))
