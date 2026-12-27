"""Post-lock descriptive contrasts. Never used by the solver or for roster construction."""
from common9 import *
from collections import defaultdict, Counter

def report(label):
    roster=load(label+'/lock.json')
    openings=[]
    shared=defaultdict(Counter)
    for i,row in enumerate(roster['sample'][1:],1):
        wave=load(f'{label}/{i}.gz')['results']
        cold=load(f'cold/{label}/{i}.gz')['results']
        assert all(rec['ok']for rec in cold.values())
        ref=wave['r']
        for arm,z in wave.items():
            if arm in 'Pr' or z['tape']==ref['tape']:continue
            step=next(k for k,(a,b) in enumerate(zip(z['tape'],ref['tape'])) if a!=b)
            assert z['hashes'][:step+1]==ref['hashes'][:step+1]
            n=0
            for j,q in enumerate(z['quotes']):
                if n+q['size']>step:break
                n+=q['size']
            diag=next((v for v in cold[arm]['diagnostics']if v['stage']==j),None)
            a=list(q['base'].to_bytes(q['base_len'],'little'))
            assert z['codes'][n:n+q['size']]==q['path'] and ((diag is not None)==(q['anchor']!=q['winner']))
            pred={} if diag is None else dict(lead=diag['fit']/diag['n'],again1=diag['rerun'][0]/diag['n'],
                                               again2=diag['rerun'][1]/diag['n'])
            openings.append(dict(rank=row['rank'],room=row['room'],arm=arm,step=step,turn=z['turns'][step],
                stage=j,from_step=n,change=int(bool(diag)),offered=q['k'],phase=q['phase'],to=q['chosen_phase'],
                anchor_prefix_r=int(a==ref['codes'][n:n+len(a)]),anchor='.'.join(map(str,a)),
                chosen='.'.join(map(str,q['path'])),old=cold['r']['effects'][step],new=cold[arm]['effects'][step],
                saved=ref['loss']-z['loss'],extra_potions=z['drink']-ref['drink'],**pred))
        for a,b in [('A','B'),('B','C'),('D','C'),('N','M')]:
            if a not in wave or b not in wave:continue
            first=wave[a];second=wave[b]
            total=shared[row['room'],a,b]
            step=0
            for x,y in zip(first['quotes'],second['quotes']):
                assert first['hashes'][step]==second['hashes'][step] and x['key']==y['key']
                assert [v[:5]for v in x['options']]==[v[:5]for v in y['options']]
                total.update(dict(quotes=1,contested=int(x['k']>1),mixed=int(len(set(v[4]for v in x['options']))>1),
                    prices=int(x['options']!=y['options']),maps=int(x['map']!=y['map']),
                    any_selection=int(x['winner']!=x['anchor']or y['winner']!=y['anchor']),
                    switched=int(x['path']!=y['path']),from_phase=int(x['phase']),
                    a_cross=int(x['chosen_phase']!=x['phase']),b_cross=int(y['chosen_phase']!=y['phase'])))
                if x['path']!=y['path']:break
                step+=x['size']
    if openings:table(label.upper()+'-DIVERGENCE.csv',openings)
    if shared:table(label.upper()+'-SHARED.csv',[dict(room=room,ref=a,arm=b,**ctr)for (room,a,b),ctr in shared.items()])
    print(label,len(openings),list(shared.items())[:1])
if __name__=='__main__':
    for a in sys.argv[1:]:report(a)
