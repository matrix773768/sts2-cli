"""Crosscheck the paired-world observers and keep the full reference versus paired draws."""
from pairs7 import *
from swap_f6 import paired
def intake():
    blocked={r['id']for r,b in panel('tune')}
    rows=[r for r,b in panel('hard')if r['id']not in blocked]
    assert len(rows)==162
    pack('extraDev',rows)
    make('extraPairs','extraDev')
    plan=dict(criterion='development replication only, disjoint cases, donors may recur. No new histories.',source='Push plus nomination',
        ordinary='one hash-selected pair for each entry with a non-flat two-pass comparison',
        extra='one additional divergent choice from that same fight where available. Never count these as independent fights.',
        pilot='P-compat 64 family 11, Push 12 family 12, timing variants family 21 (6 or 128).',
        repeat='P-compat 80 family 13, probe methods to be selected on pilot before reading these independent labels.',
        gap='second minus first settlement HP. Reference continuation approximate. Use paired noise and decisive subset; include flat gaps. Group donors jointly for CIs.')
    stamp('PAIR_SCOPE',plan,[H/'pilotPairs.json',H/'extraPairs.json',H/'extraDev.gz'],
          modules=['depth7.py','labor7.py','pairs7.py','bridge7.py','economy7.rs','horizon7.py'])
def check(name,group,step=1):
    setup();guard(True)
    t=tick();stats=Counter()
    with closing(port.Paired())as h:
        for o,r,b in load(group):
            pulse('check'+name)
            p=W/name/('%04d.gz'%o['index'])
            z=get(p);assert o==z['o']
            first=None
            for k,both in enumerate(z['samples']):
                if k%int(step):continue
                for i,m in enumerate(both):
                    assert i==m['a']and m['key']==ticket(o['index'],k+z['offset'],z['cfg'][1])
                    assert m['tape'][:len(o['words'][i])]==o['words'][i]
                    trial=paired(h,b,o['prefix']+m['tape'],o['j'],m['key'])
                    root=trial[o['j']]
                    if first is None:first=root
                    assert root==first and trial[-1]['settled']==m['hp']
                    assert len(trial)==len(o['prefix'])+len(m['tape'])+1
                    stats.update(actions=len(m['tape']),samples=1)
            if o['index']%10==0:print(name,o['index'],stats['samples'],flush=True)
    print(stats)
    log(H/'jobs'/('check'+name+'.json'),dict(states=stats,step=int(step),ns=tick()-t,group=group))
if __name__=='__main__':
    if sys.argv[1]=='make':intake()
    else:check(*sys.argv[1:])
