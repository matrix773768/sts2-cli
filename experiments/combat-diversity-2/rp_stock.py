"""Read fresh/train only. Parent identity, tapes, and fixed-floor join precede all W runs."""
from cd import *
from dataset import Dataset
from rp_history import expand
from library import split
from concurrent.futures import ProcessPoolExecutor
import gc
def chunk(task):
    gc.disable();safe()
    j,refs=task;dest=Z/'store'/f'{j:03}.json.gz'
    if dest.exists():return pin(dest)
    rows=[]
    for ref,items in refs:
        shard=read(open_pin(ref));assert shard['kind']=='fresh'
        pub=load(shard['public']);idx=load(shard['index']);cards=pub['cards'];proofs=load(shard['extra']['bundle'])
        for pos,k in items:
            x=idx['fights'][pos];y=pub['fights'][pos];s=x['seed'];start=x['entry_step']
            assert x['partition']==split(s)=='train' and x['room'] in TIERS and x['act']==2 and x['C'] and x['TD'] and x['policy']=='P0'
            t=proofs[x['receipt']];assert t['seed']==s and t['verification']=='FULL'
            assert t['tape'][start:x['last']+1]==[u[0] for u in y['actions']]
            assert len(y['cs'])==x['C'] and x['entry']==y['opening']['hp']
            entry=dict(y['permanent'],deck=[cards[a] for a in y['permanent']['deck']])
            rows.append(dict(id=donor(s),seed=s,j=k,start=start,room=x['room'],encounter=x['enc'],public=entry,prefix=t['tape'][:start],
                opening=expand(y['opening'],cards),floor=x['floor'],raw=ref,ordinal=pos,receipt=x['receipt'],trace=x['trace'],
                actual=dict(entry_hp=x['entry'],before=y['before'])))
    return put(dest,rows)
def main():
    safe();start=time.perf_counter();v=Dataset(verify=True)
    fam,_,_,b=v.pool(2,'Boss','P0','train',True,('fresh',))
    assert (len(fam),len(b),int(v.fights[b]['n'].sum()))==(24628,24628,120541)
    elite,_,_,more=v.pool(2,'Elite','P0','train',True,('fresh',))
    assert len(more)==38468,len(more)
    b=list(b)+list(more)
    blocks=defaultdict(list)
    for j in b:
        t=v.fights[j];blocks[int(t['shard'])].append((int(t['ordinal']),int(j)))
    work=[(v.index['shards'][k],blocks[k]) for k in sorted(blocks)]
    parts=[];print('verified',len(work),flush=True)
    with ProcessPoolExecutor(4) as pool:
        for k,p in enumerate(pool.map(chunk,[(i//32,work[i:i+32]) for i in range(0,len(work),32)])):
            parts.append(p)
            if k%10==0:print(k,round(time.perf_counter()-start,1),free(),flush=True)
    roster=[];counts=Counter()
    for j,ref in enumerate(parts):
        for i,x in enumerate(load(ref)):
            u=x['id'];room=x['room'];v=x['public']
            roster.append([u,j,i,room,x['encounter'],x['floor'],v['hp'],v['max'],v['gold'],len(v['potions']),v['relics'],x['start']])
            counts[room,x['encounter'],x['floor']]+=1
    assert len(set((r[0],r[-1]) for r in roster))==len(roster)
    print('elite families',len(elite),'floors',counts,flush=True)
    print(put(Z/'stock.json',dict(refs=parts,roster=stable(Z/'index.json.gz',roster),families=len(elite),release=pin(RELEASE),elapsed=time.perf_counter()-start)),flush=True)
if __name__=='__main__':main()
