"""Offline only. Measure actual W input changes under one-field visibility probes."""
from trajectory import *
import copy,gc
from effects import POWERS
def scorer():
    import arena
    nv=arena.nv;nv.p.torch.set_num_threads(1)
    lane=nv.Lane('O96','compact');lane.clock=Counter()
    ck=nv.p.torch.load(open_pin(WEIGHT['ckpt']),map_location='cpu',weights_only=True)
    lane.sc.model.load_state_dict(ck['weights'],strict=True);lane.sc.model.eval()
    assert arena.tensor_id(lane.sc.model)==WEIGHT['hash']
    h=[];original=lane.sc.model.forward
    def intercept(table,index,groups):
        h.clear()
        for rows in table[index.long()].numpy():
            h.append(hashlib.sha256(packed([groups,list(rows.shape)])+rows.tobytes()).hexdigest())
        return original(table,index,groups)
    lane.sc.model.forward=intercept
    return lane,h
def alternative(name,board):
    if name=='BodySlam':
        if board['block']>0:return 'block',dict(board,block=0)
    elif name=='AshenStrike':
        if board['exhaust']:return 'exhaust',dict(board,exhaust=[])
    else:
        k=name.removesuffix('Card')
        if any(t==k and n>0 for t,n in board['powers']):
            return k,dict(board,powers=[r for r in board['powers'] if r[0]!=k])
def main():
    safe(True);lane,rows=scorer();count=Counter();result=[];menus=[]
    gc.disable()
    for i,p in enumerate([q for stage in STAGES for q in read(Z/stage/'analysis.json')['blocks']]):
        if i%30==0:print(i,count,flush=True);safe(True)
        for item in load(p)['rows']:
            if item['status']!='FULL':continue
            events=item['events'];lookup=defaultdict(set)
            for e in events:
                for k in e['post']:lookup[k].add((e['use'],e['tag'],e['state']))
            audit=int(item['unit'][:8],16)%96==0
            if not lookup and not audit:continue
            x=load(item['bundle']);w=x['answer']['world'];deck=w['audit_root_public']['deck'];f=w['settled'][0]
            if audit:
                r=next((r for r in w['search_log'] if r.get('scores')),None)
                if r:
                    out=lane.compact_values([o['end'] for o in r['options']],deck)
                    assert out==r['scores'],(item['unit'],r['step'])
                    menus.append([item['unit'],r['step'],sig(out)])
            for k,uses in sorted(lookup.items()):
                t,b=f['cs'][k];assert not b.get('terminal')
                samples=[b];meta=[]
                for name,tag,state in sorted(uses):
                    alt=alternative(name,b)
                    if not alt:continue
                    field,mutant=alt
                    samples.append(mutant);meta.append([name,tag,state,field])
                count['post_C']+=1
                if not meta:continue
                rows.clear();scores=lane.compact_values(samples,deck)
                assert len(rows)==len(samples)==len(scores)
                for j,(use,tag,status,field) in enumerate(meta,1):
                    visible=rows[j]!=rows[0]
                    count[field]+=1;count['visible']+=int(visible)
                    result.append(dict(unit=item['unit'],C=k,step=t,tag=tag,state=status,use=use,field=field,
                        visible=int(visible),actual=rows[0],variant=rows[j],prediction=scores[0],changed=scores[j]))
    print(count,len(menus),flush=True)
    ref=put(Z/'features.json.gz',dict(data=result,counts=count,menus=menus,tensor=WEIGHT['hash'],evidence={stage:pin(Z/stage/'analysis.json') for stage in STAGES}))
    emit('features.json',dict(data=ref,counts=count,menus=len(menus),examples=result[:8]))
if __name__=='__main__':main()
