"""Account for published source bytes, timed proof stages and technical exclusions."""
from dataset import *
import csv

def summarize():
    v=Dataset()
    sealed=read(RES/'verified.json')
    assert pin(v.path)==sealed['catalog']
    groups=defaultdict(Counter);codes=defaultdict(Counter)
    widths=Counter()
    for i,ref in enumerate(v.index['shards']):
        if i%400==0:gate(1500000000,True)
        receipt=read(open_pin(ref));key=receipt['kind'];x=receipt['extra']
        a=groups[key];a['shards']+=1
        a['public_bytes']+=receipt['public']['bytes']
        a['index_bytes']+=receipt['index']['bytes']
        a['cache_bytes']+=receipt['cache']['bytes']
        for p in (ASSET/ref['path']).parent.iterdir():
            if p.is_file():widths[key]+=p.stat().st_size
        if key=='act':
            a.update(read_s=x['load'],repair_s=x['repair'],task_s=x['elapsed'])
        elif key in ('routes','legacy','diverse'):
            a.update(replay_s=x['replay'],task_s=x['elapsed'])
            codes[key].update(t[1] for t in x['excluded'])
        elif key=='fresh':
            a.update(full_s=x['proof_s'],task_s=x['seconds'],passed_B=x['B'],passed_C=x['C'],
                     worlds=len(x['seeds']),worker_ns=x['cpu_ns'])
            for s,status,ref0 in x['issues']:
                note=obj(open_pin(ref0))
                if status=='failure':
                    status='planned C missing' if 'planned C missing' in note.get('error','') else 'other failure'
                codes[key][status]+=1
        elif key.startswith('third-'):
            a.update(task_s=x['time'],worlds=x['assigned'])
            for s,status,ref0 in x['issues']:
                if status=='technical' and 'projection' in obj(open_pin(ref0))['error']:status='projection'
                codes[key][status]+=1
    for k,a in groups.items():
        t=v.index['sources'][k];a.update(t)
        a['shard_bytes']=widths[k]
        a['C_per_shard_GB']=1e9*a['C']/widths[k]
        u=sealed['counts'][k]
        if k=='fresh':
            assert (a['passed_B'],a['passed_C'],a['worlds'])==(u['b'],u['c'],u['assigned'])
        if 'worlds' in a:assert sum(codes[k].values())==u['unresolved']
    table('production.csv',[dict(source=k,**a) for k,a in groups.items()])
    table('exclusions.csv',[dict(source=k,reason=h,n=n) for k,v0 in sorted(codes.items()) for h,n in v0.items()])
    stats=[]
    for k,q in [('only-new',('fresh',)),('new-with-paired',('fresh','paired')),('legacy-only',('legacy',)),
                ('new-and-legacy',('legacy','fresh','paired')),('all',None)]:
        f=v.fights
        mask=(f['act']==2)&(f['split']==v.number('split','train'))&(f['n']>0)&(f['policy']==v.number('policy','P0'))
        if q:mask&=np.isin(f['source'],[v.number('source',a) for a in q])
        for name in ('all','Hard','Ordinary','Elite','Boss'):
            ok=mask.copy()
            if name=='Hard':ok&=np.isin(f['group'],[v.number('group',z) for z in TIERS])
            elif name!='all':ok&=f['group']==v.number('group',name)
            t=f[ok];r=v.points[ok[v.points['battle']]]
            assert len(r)==t['n'].sum()
            stats.append(dict(pool=k,room=name,fights=len(t),families=len(np.unique(t['seed'])),
                   builds=len(np.unique(t['build'])),entrances=len(np.unique(t['entrance'])),
                   C=len(r),TD_chains=int(t['td'].sum()),TD_C=int(t['n'][t['td']>0].sum()),
                   W=len(r),T_slots=int(t['roster'].sum()),negative=int((r['h']<r['y']).sum())))
    table('natural.csv',stats)
    print(stats[:5],flush=True)

if __name__=='__main__':summarize()
