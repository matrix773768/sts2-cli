"""Disjoint source slots, hash priorities and conditional keys. No outcomes used."""
from lab15 import *
from rp_pool12 import origins,identity,old_domains,FIX,SOURCE
from rp_native12 import KEYS
from rp_query7 import ALL
import numpy as np
DOMAIN='rp15-v1'
def rank(kind,*keys):return sig([DOMAIN,kind,*keys])
def keys_for(tag,s,e):
    def pair(k):
        t=['risk7',tag,s,e,k]
        return [str(int(sig(t+['engine'])[:16],16)),int(sig(t+['actor'])[:16],16)%2100000000+12345]
    return [pair(i) for i in range(4)]
def partition():
    past,enc=old_domains()
    for f in (NINE,TEN,ELEVEN):
        cfg=read(f/'results/config.json')
        assert sig(past)==cfg['historical']['hash'] and sig(enc)==cfg['historical']['enc_hash']
        past+=cfg['canon']
    p=read(J12/'design/partition.json')
    assert sig(past)==p['digest'] and sig(enc)==p['encoder_hash']
    prior=past+enc+p['canon']
    q=read(J13/'design/partition.json')
    assert q['history']==sig(prior) and q==read(R13/'results/partition.json')
    prior+=q['canon']
    sets={k:{v[k] for v in prior} for k in ('seed','canon','master','low32')}
    registry=fast(J13/'design/prior.json.gz')
    previous=[v for stage in ['PN','PS','PT','K1','A','B','TA','TB']
              for v in fast(J13/'design'/f'{stage}-questions.json.gz')['keys']]
    reserved=set(registry['actors'])|{v['actor'] for v in previous}
    order={};fresh=[];collisions=[]
    for j,(role,n) in enumerate([('PT',10),('PF',10),('T',192),('F',192)]):
        start=1865000000+j*100000
        group=order[role]=[]
        for s in sorted(range(start,start+4096),key=lambda s:rank('slot',role,s)):
            v=identity(s)
            if s in reserved or any(v[k] in sets[k] for k in sets):
                collisions.append(v)
                continue
            for k in sets:sets[k].add(v[k])
            group.append(s);fresh.append(v)
            if len(group)==n:break
        assert len(group)==n
    engines=set(registry['keys']);actors=set(registry['actors'])
    for v in previous:
        assert v['key'] not in engines and v['actor'] not in actors
        engines.add(v['key']);actors.add(v['actor'])
    assert not actors & {v['seed'] for v in fresh}
    actors.update(sets['seed'])
    archive=dict(keys=sorted(engines),actors=sorted(actors),prior=sha(J13/'design/prior.json.gz'))
    if not KEYS.exists():put5(KEYS,archive)
    assert fast(KEYS)==archive
    slots={};redraws=[]
    for role,group in order.items():
        depth=3 if role.endswith('T') else 5
        for pos,s in enumerate(group):
            act=1+pos%2
            slot=slots[str(s)]=dict(role=role,pos=pos,seed=s,act=act,depth=depth,order=rank('matrix',role,s),regions={})
            if depth==3:
                rng=np.random.default_rng(int(rank('survey',role,s)[:16],16))
                slot['uniform']=sorted(rng.choice(64,4,replace=False).tolist())
            for reg in (['Overgrowth','Underdocks'] if act==1 else ['Hive']):
                enemies=slot['regions'][reg]=[]
                for offset in (0,3):
                    e=min(ALL[reg][offset:offset+3],key=lambda e:rank('enemy',role,s,reg,e))
                    val=dict(enemy=e,folds=[])
                    for fold in ('A','B'):
                        for inc in range(100):
                            tag=f'{DOMAIN}/{role}/{s}/{e}/{fold}/{inc}'
                            seq=keys_for(tag,s,e)
                            if (len(set(a for a,b in seq))==len(set(b for a,b in seq))==4
                                and all(a not in engines and b not in actors and int(a)!=b and int(a)!=s for a,b in seq)):break
                        else:raise RuntimeError('key space')
                        if inc:redraws.append(tag)
                        for a,b in seq:engines.add(a);actors.add(b)
                        val['folds'].append(dict(fold=fold,tag=tag,pairs=seq))
                    enemies.append(val)
    return dict(order=order,slots=slots,canon=fresh,version=DOMAIN,head=HEAD,contract=sha(CONTRACT),policy=sha(POLICY),
         history=sig(prior),past=len(prior),registry=pin(KEYS),redraws=redraws,collisions=collisions,identity=FIX,
         window='min SHA256 via rank(window,role,seed,act,eligible start ordinal); no replacement',
         boot=dict(reps=30000,T=150003,F=150005),protocol=sha(R14/'results/protocol.json'))
def generate(role,n):
    p=read(PLAN)
    count=len(p['order'][role]) if role.startswith('P') else read(RULE)['slots']
    if not (SOURCE/role/'manifest.json.gz').exists():origins(role,n,p['order'][role][:count],CUTOFF)
    x=fast(SOURCE/role/'manifest.json.gz')
    assert [z['seed'] for z in x['items']]==p['order'][role][:count]
if __name__=='__main__':
    gate(2000000000)
    if sys.argv[1]=='pilot':
        if not PLAN.exists():put5(PLAN,partition())
        print('slots',sha(PLAN),elapsed(),flush=True)
        for role in ('PT','PF'):generate(role,10)
    else:
        assert sha(PLAN)==read(RULE)['partition']
        for role in ('T','F'):generate(role,12)
