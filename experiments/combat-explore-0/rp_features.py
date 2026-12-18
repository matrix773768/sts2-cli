"""Inspect real before/after omitted revive state, token collisions, and native input equality."""
from live import *
from cards import fast
import copy,zlib
def main():
    safe()
    inventory=Counter();tokens=defaultdict(set);cc=0
    for ref in read(Z/'inventory-train.json')['shards']:
        for f in fast(ref)['families'].values():
            for b in f['battles']:
                for t,p in b['cs']:
                    cc+=1
                    for k,v in p:
                        inventory[k]+=1;tokens[1+zlib.crc32(k.encode())%8191].add(k)
    assert cc==246377
    nv.p.torch.set_num_threads(1)
    model=nv.Lane('O96','compact');model.clock=Counter()
    ck=nv.p.torch.load(open_pin(WEIGHT['ckpt']),map_location='cpu',weights_only=True)
    model.sc.model.load_state_dict(ck['weights'],strict=True);model.sc.model.eval()
    assert arena.tensor_id(model.sc.model)==WEIGHT['hash']
    h=[];original=model.sc.model.forward
    def tap(table,index,groups):
        h.clear()
        for rows in table[index.long()].numpy():h.append(hashlib.sha256(packed([groups,list(rows.shape)])+rows.tobytes()).hexdigest())
        return original(table,index,groups)
    model.sc.model.forward=tap;examples=[];roll=Counter()
    for ref in read(Z/'echo.json')['refs']:
        d0=fast(ref);o=fast(d0['source']);root=o['r'];stage=Path(d0['source']['path']).parts[-3]
        deck=o['public']['deck']
        for i,b in enumerate(d0['batches']):
            for name,arm in b['arms'].items():
                hit=[t for t,es in arm['events'] if 'hit:LizardTail' in es]
                if not hit:continue
                assert len(hit)==1
                t=hit[0];f=o['results'][i]['runs'][name]['settlement']
                cs=[(j,c) for j,c in f['cs'] if j>t]
                assert ['LizardTail',None] in o['public']['board']['relics']
                row=dict(panel=stage,id=root['id'],i=i,arm=name,revive_step=t,earlier=root['hp'],Y=f['hp'],
                         after_C=len(cs),projected_before='null')
                roll[stage]+=1
                if cs:
                    j,c=cs[0];assert ['LizardTail',None] in c['relics']
                    copies=[copy.deepcopy(c) for _ in range(2)]
                    for value,x in enumerate(copies):
                        for v in x['relics']:
                            if v[0]=='LizardTail':v[1]=value
                    scores=model.compact_values([c,*copies],deck)
                    assert h[0]==h[1]!=h[2] and scores[0]==scores[1]
                    row.update(C_step=j,hp=c['hp'],projected_after='null',original=h[0],with_zero=h[1],with_one=h[2])
                examples.append(row)
    print('samples',roll,'strict later C',sum(q['after_C']>0 for q in examples),flush=True)
    table('revives.csv',examples)
    emit('tokens.json',dict(C=cc,kinds=len(inventory),names=inventory,
        collisions=[sorted(v) for v in tokens.values() if len(v)>1],cases=len(examples),
        strict_later=sum(q['after_C']>0 for q in examples),weights=WEIGHT['hash']))
if __name__=='__main__':main()
