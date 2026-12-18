"""Replay W logits on frozen menus, no access to any intervention outcomes."""
from live import *
from cards import fast
from rp_census import target
import copy
def main():
    safe()
    ids=[str(s)+'-W40-TD' for s in SEEDS];sel=read(P/'choices.json')['selection']
    from types import SimpleNamespace
    nv.p.torch.set_num_threads(1)
    lab=SimpleNamespace(lanes={})
    for k in ids:
        ck=nv.p.torch.load(open_pin(sel[k]['ckpt']),map_location='cpu',weights_only=True)
        a=nv.Lane('O96','compact');a.clock=Counter()
        a.sc.model.load_state_dict(ck['weights'],strict=True);a.sc.model.eval()
        assert arena.tensor_id(a.sc.model)==sel[k]['hash']
        lab.lanes[k]=a
    lane=lab.lanes[W]
    # Capture dereferenced feature rows, including the grouping and true padding.
    actual=lane.sc.model.forward;capture=[]
    def intercept(table,indices,groups):
        capture.clear()
        for arr in table[indices.long()].numpy():capture.append(hashlib.sha256(packed([groups,list(arr.shape)])+arr.tobytes()).hexdigest())
        return actual(table,indices,groups)
    lane.sc.model.forward=intercept
    panels=[x for stage in ('main','extra') for x in read(Z/stage/'allocation.json')['roots'] if x['window']=='menu']
    result=[];tests=[];matches=[];covered=set()
    for r in panels:
        safe()
        d0=fast(r['trace']);w=fast(d0['world'])['a'][W]['world'];deck=w['audit_root_public']['deck']
        q=next(v for v in w['search_log'] if v['step']==r['step']);o=q['options']
        ends=[x['end'] for x in o];i=r['deploy'];j=r['alt']
        row=dict(id=r['id'])
        for k in ids:
            ans=lab.lanes[k].compact_values(ends,deck)
            if k==W:assert ans==q['scores'],(r['id'],ans[:4],q['scores'][:4])
            row[k]=ans[j]-ans[i]
        live=[l for l,b in enumerate(ends) if b.get('terminal')!=True]
        hashes=dict(zip(live,capture if live else [],strict=True))
        if i in hashes and j in hashes:row['same_input']=hashes[i]==hashes[j]
        for l in live:
            for m in live:
                if m<l and hashes[m]==hashes[l] and ends[m]!=ends[l]:
                    matches.append(dict(id=r['id'],i=m,j=l,input=hashes[l],different=[k for k in ends[l] if ends[l][k]!=ends[m][k]]))
        row['all_negative']=int(all(row[k]<0 for k in ids));result.append(row)
        slot=i if r['use_now'] else j
        if slot not in live:continue
        b=ends[slot];power=target(r['card'][0])
        for p in sorted(set(dict(b['powers']))):
            if p!=power and p in covered:continue
            covered.add(p)
            change=copy.deepcopy(b)
            for v in change['powers']:
                if v[0]==p:v[1]+=1;break
            alt=dict(b,turn=b['turn']+1)
            vals=lane.compact_values([b,change,alt],deck)
            tests.append(dict(id=r['id'],card=r['card'][0],index=slot,power=p,target=p==power,amount=dict(b['powers'])[p],
                base=capture[0],plus_one=capture[1],turn_plus_one=capture[2],power_visible=capture[0]!=capture[1],
                turn_visible=capture[0]!=capture[2],shift=vals[1]-vals[0]))
    print('blind',len(result),len(tests),len(matches),flush=True)
    print(put(Z/'blind.json',dict(rows=result,tests=tests,matches=matches,weights={k:sel[k] for k in ids})))
if __name__=='__main__':main()
