"""Audit training IDs, choose entrances by hash before opening their results, materialize P0 public projections."""
from explore import *
from dataset import Dataset
from rp_history import expand
from library import split,digest
from concurrent.futures import ProcessPoolExecutor
import gc
def draw(v):
    groups={};ids=[]
    for g,expected in zip(TIERS,[(38468,29547,125836),(24628,24628,120541)]):
        fam,_,_,b=v.pool(2,g,'P0','train',True,('fresh',))
        assert (len(b),len(fam),int(v.fights[b]['n'].sum()))==expected
        groups[g]=defaultdict(list)
        for j in b:groups[g][int(v.fights[j]['seed'])].append(int(j))
        ids.extend(map(int,b))
    assert len(ids)==63096 and len(set(map(int,v.fights[ids]['seed'])))==38113
    seen=set();phase={};blocks=defaultdict(list)
    for name,n in [('pilot',16),('main',512)]:
        plans=[]
        for g in ('Boss','Elite'):
            c=groups[g];seq=sorted(set(c)-seen,key=lambda s:sig(['CE0-panel-v1',name,g,s]))[:n]
            seen.update(seq)
            plans.append([min(c[s],key=lambda j:sig(['CE0-within-v1',name,g,s,j])) for s in seq])
        phase[name]=[j for pair in zip(*plans) for j in pair]
    assert len(seen)==1056
    for j in ids:
        t=v.fights[j];blocks[int(t['shard'])].append((int(t['ordinal']),j))
    return phase,blocks
def chunk(task):
    gc.disable();safe()
    num,batch,chosen=task
    path=Z/'chunks'/f'{num:03}.json.gz'
    if path.exists():return pin(path)
    families={};counts=Counter();root={}
    for ref,items in batch:
        shard=read(open_pin(ref));assert shard['kind']=='fresh'
        pub=obj(open_pin(shard['public']));idx=obj(open_pin(shard['index']))
        proofs=obj(open_pin(shard['extra']['bundle']));cards=pub['cards']
        for i,j in items:
            x=idx['fights'][i];y=pub['fights'][i];s=x['seed'];g=x['room'];start=x['entry_step']
            assert x['partition']==split(s)=='train' and g in TIERS and x['act']==2 and x['TD'] and x['C'] and x['policy']=='P0'
            t=proofs[x['receipt']];assert t['seed']==s and t['verification']=='FULL'
            assert t['tape'][start:x['last']+1]==[u[0] for u in y['actions']]
            assert len(y['cs'])==x['C'] and x['entry']==y['opening']['hp']
            deck=[cards[k] for k in y['permanent']['deck']]
            info=families.setdefault(s,dict(tape=t['tape'],battles=[]))
            assert info['tape']==t['tape']
            entry=dict(j=j,start=start,end=x['last'],g=g,enc=x['enc'],
                 deck=[[c['kind'],c['level'],c['card_type']] for c in deck],
                 cs=[[p,b['powers']] for p,b,_ in y['cs']],initial=y['opening']['powers'],
                 hand=[[cards[k]['kind'],cards[k]['level']] for k in y['opening']['hand']])
            info['battles'].append(entry)
            counts[g]+=1;counts['C']+=x['C']
            if j in chosen:
                perm=dict(y['permanent'],deck=deck)
                r=dict(seed=s,j=j,start=start,room=g,encounter=x['enc'],public=perm,prefix=t['tape'][:start],
                    floor=x['floor'],index=x,raw=ref,opening=expand(y['opening'],cards),
                    actual=dict(entry_hp=x['entry'],hp=x['Y'],win=x['win'],before=y['before'],after=y['after'],
                                actions=y['actions'],potions=x['used']))
                root[j]=stable(Z/'entries'/f'{j}.json.gz',r)
    return put(path,dict(counts=counts,roots=root,families=families,refs=[ref for ref,_ in batch]))
def main():
    v=Dataset(verify=True);phases,blocks=draw(v)
    chosen=set(sum(phases.values(),[]))
    design=stable(Z/'sampling.json',dict(phases=phases,catalog=pin(RELEASE),source=sha(Path(__file__))))
    print('pool and allocation',design,len(blocks),flush=True)
    order={j:i for i,j in enumerate(sum(phases.values(),[]))}
    keys=sorted(blocks,key=lambda k:min(order.get(j,1000000) for i,j in blocks[k]))
    work=[(v.index['shards'][k],blocks[k]) for k in keys]
    shards=[];c=Counter();start=time.perf_counter()
    with ProcessPoolExecutor(4) as pool:
        for i,r in enumerate(pool.map(chunk,[(i//32,work[i:i+32],chosen) for i in range(0,len(work),32)]),1):
            c.update(obj(open_pin(r))['counts']);shards.append(r)
            if i%10==0 or i==1:print('chunks',i,c,round(time.perf_counter()-start,1),flush=True)
    assert c==dict(Elite=38468,Boss=24628,C=246377)
    print(put(Z/'inventory-train.json',dict(shards=shards,counts=c,design=design)),flush=True)
if __name__=='__main__':main()
