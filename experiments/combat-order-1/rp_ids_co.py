from co import *
from rp_register import identity as canon,old_domains,DOMAINS
def allocate():
    safe();physical()
    source=X/'design/partition.json.gz'
    assert pin(source)==read(RELEASE)['partition']
    old=obj(source)
    past,enc=old_domains()
    for n in (9,10,11):
        cfg=read(T.with_name(f'outer-replay-{n}')/'results/config.json')
        assert sig(past)==cfg['historical']['hash'] and sig(enc)==cfg['historical']['enc_hash']
        past+=cfg['canon']
    a,b,c=[read(open_pin(z)) for z in old['sources']]
    assert sig(past)==a['digest'] and sig(enc)==a['encoder_hash']
    prior=past+enc+a['canon']
    for layer in (b,c):
        assert layer['history']==sig(prior)
        prior+=layer['canon']
    forbidden=set(obj(open_pin(c['registry']))['actors'])
    for v in c['slots'].values():
        for region in v['regions'].values():
            for item in region:
                for fold in item['folds']:forbidden.update(x[1] for x in fold['pairs'])
    assert old['actor_hash']==sig(sorted(forbidden))
    past_seeds=set(old['act'])|{n for s,k in DOMAINS.values() for n in range(s,s+k)}
    prior.extend(canon(n) for n in sorted(past_seeds))
    assert old['prior']==sig(prior)
    extra=set(sum(old['roles'].values(),[]))|{z[1] for z in old['blocked']}
    prior.extend(canon(n) for n in sorted(extra))
    # Include prior rejected and unconsumed tails too.
    forbidden.update(range(1934000000,1934801000))
    key=('seed','canon','low32','master')
    old_ct=obj(REG)
    assert old_ct['excluded']==len(prior) and old_ct['prior']==sig(prior)
    prior.extend(old_ct['reserved'])
    parent_n=obj(REG.parents[1].parent/'combat-train-1-natural/main/plan.json.gz')
    assert parent_n['blocked']==len(prior)
    prior.extend(parent_n['reserved'])
    # Keep even the unconsumed CT1/CT1N candidate ranges excluded.
    forbidden.update(range(2014600000,2015000000))
    prev=obj(CEX/'registry.json.gz')
    assert prev['history']==sig(prior)
    prior.extend(prev['reserved'])
    forbidden.update(range(2015600000,2015810000))
    for x in obj(CEX/'frame.json.gz'):forbidden.add(x['seed'])
    for t in ['one','two','elite']:
        for f in (CD/t/'issued').glob('*.json'):
            for v in read(f):
                forbidden.add(v['search'])
                if v['battle']!=None:forbidden.add(v['battle']%(2**32))
    before=obj(SI/'ids.json.gz')
    assert sig(prior)==before['history']
    prior.extend(before['reserved'])
    forbidden.update(obj(SI/'reserved.json.gz'))
    forbidden.update(t['seed'] for t in obj(SI/'frame.json.gz'))
    forbidden.update(range(2016100000,2016410000))
    seen={k:set(z[k] for z in prior) for k in key}
    reserved=[];new={};rejected=[]
    for role,count,origin in [('pilot',64,2017100000),('demo',8,2017110000),('dev',64,2017200000),('confirm',512,2017300000),('whole',32,2017400000)]:
        bucket=new[role]=[]
        for n in sorted(range(origin,origin+count+128),key=lambda i:sig(['CO1-v1/world',role,i])):
            row=canon(n)
            if n in forbidden or row['low32'] in forbidden or any(row[k] in seen[k] for k in key):
                rejected.append([role,n]);continue
            for k in key:seen[k].add(row[k])
            reserved.append(row);bucket.append(n)
            if len(bucket)==count:break
        assert len(bucket)==count
    assert not (set(sum(new.values(),[]))&extra)
    cfg=read(POLICY)
    for v in [cfg['engine'],cfg['jb'],cfg['b40'],*cfg['outside'].values()]:
        assert sha(ASSET/v['path'])==v['sha256']
    pins=read(legacy.D/'native-v1/artifact.json')
    refs=[pins['binary'],pins['proof'],read(legacy.D/'layered-v1/artifact.json')['binary'],read(X/'build/ready.json')['binary']]
    for v in refs:open_pin(v)
    from dataset import Dataset
    v=Dataset(verify=True)
    counts={}
    for room in TIERS:
        f,_,_,idx=v.pool(2,room,'P0','train',True,('fresh',))
        counts[room]=[len(f),len(idx)]
    assert counts=={'Boss':[24628,24628],'Elite':[29547,38468]}
    print(counts,len(prior),len(rejected),flush=True)
    stable(Z/'reserved.json.gz',sorted(forbidden|{r[k] for r in prior+reserved for k in ('low32','seed')}))
    blind=defaultdict(list);active=set()
    for g in range(1,11):
        root=SI/'main'/f'g{g:02d}'
        for t in load(read(root/'roots.json')['raw']):
            if t['source']!='natural':continue
            assert t['env'] not in active;active.add(t['env'])
            blind[t['room']].append((g,t['entry'],t['env'],t['seed']))
    stream=[]
    for room in TIERS:
        assert len(blind[room])==6400
        blind[room].sort(key=lambda t:sig([SALT,'rank',room,t]))
    for pair in zip(*[blind[r] for r in TIERS],strict=True):stream.extend(pair)
    print(put(Z/'slate.json.gz',dict(pilot=stream[:32],dev=stream[32:288],train=stream[288:4384])))
    print(put(Z/'reserve.json.gz',dict(reserved=reserved,roles=new,rejected=rejected,keys=key,counts=counts,
        history=sig(prior),excluded=len(prior),actor=sig(sorted(forbidden)),source=pin(source),parent=pin(REG),engines=refs,
        salt=SALT,training='SI1 natural W / fresh P0 only',dev='SI1 natural W disjoint',order='CO1-v1/world',created=now().isoformat())))
if __name__=='__main__':allocate()
