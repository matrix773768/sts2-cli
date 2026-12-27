"""Post-lock diagnosis only. Match subsequent observed menus within the
prespecified full-E2 sample, without using outcomes or spending more visits."""
from stats2 import *
from reprice import quotes
def diagnose():
    plan=get('plan.json')
    count=Counter()
    with service('r2',plan['L']['weights']['G']) as h,service('r2','old') as old:
        for r,rolls in load_runs('screen'):
            rank=r['rank']
            name=f'internal/{rank}.gz'
            if (OUT/name).exists():continue
            kept={}
            for i,z in enumerate(rolls):
                all_b=z['E2']
                states=trace(h,r,all_b)
                for j,(d,state) in enumerate(zip(all_b['steps'],states,strict=True)):
                    if not j or not d[13]:continue
                    key=sha(raw(state))
                    if key in kept:continue
                    block={}
                    # All unique subsequent autonomous menus under full E2.
                    for a,mode in [('G','G'),('old','G'),('T','T'),('E2','E2'),('G4','G4'),('T4','T4')]:
                        v=send(old if a=='old' else h,'menu',r,*state,mode,12,24)
                        if block:assert [q[:11] for q in block['G']['A']]==[q[:11] for q in v['A']]
                        block[a]=v
                    assert d[:17]==block['E2']['D'][0][:17]
                    refs=quotes(h,r,state,['secondary',r['key'],key],999)
                    kept[key]=dict(prices=block,refs=refs,tail=i,step=j)
                    count['short' if d[1]<=4 else 'long']+=1
                    count['different']+=int(block['G4']['D'][0][2]!=d[2])
            save(name,kept)
            print(rank,dict(count),flush=True)
if __name__=='__main__':diagnose()
