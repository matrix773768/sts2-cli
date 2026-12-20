"""Archive the engineering throughput, roles, training controls and dose rule before any training-domain dispatch."""
from bv import *
from collections import Counter
from train8 import CFG
from single import binaries
def main():
    safe()
    costs={}
    for phase,seconds in [('probe',60.),('takeover',90.),('branch-probe',26.)]:
        z=[load(f) for f in sorted((U/'blocks'/phase).glob('*.gz'))]
        assert seconds>=sum(v['wall'] for v in z)
        n=sum(v['count'] for v in z)
        slow=min([n/seconds]+[v['count']/v['wall'] for v in z[1:]])
        costs[phase]=dict(n=n,seconds=seconds,times=[v['wall'] for v in z],cpu=sum(v['cpu'] for v in z),
                rate=slow,plan=.75*slow,bytes=sum(v['size'] for v in z))
    assert [v['n'] for v in costs.values()]==[64,96,18]
    probes=Counter();changes=Counter()
    for file in sorted((U/'takeover').glob('*.gz')):
        a=load(file);assert a['verified'] and a['model']==digest(U/'models/pilot/frozen.json')
        acts={r['step']:r['ov_pre']['act'] for r in a['world']['rows']}
        for m in a['model_requests']:
            if 'picks' not in m:continue
            k=a['arm']+'/'+str(acts[m['step']])
            changes[k+'/seen']+=1
            if m['choice']!=m['base']:changes[k+'/switch']+=1
            if m['choice']==3:changes[k+'/skip']+=1
    assert all(sum(changes[k+'/'+str(i)+'/'+what] for k in 'FPT')>1 for i in [1,2] for what in ['switch','skip'])
    cpu=Counter();spent=Counter()
    for f in (U/'single-blocks/probe').glob('*.gz'):
        group=load(f)
        for ref,z in zip(group['refs'],group['receipts']):
            a=load(U/ref[0]);t=a['task'];k=t['kind']
            assert z['passed']
            probes[k]+=z['count'];cpu[k]+=z['cpu']/1e9
            spent[t['protocol']]+=z['count'];cpu[t['protocol']]+=z['cpu']/1e9
    assert probes==dict(A=160,B=120,C=120)
    costs['single']=dict(count=probes,resources=spent,cpu=cpu,seconds=38.,rate=400/38,plan=.75*400/38)
    costs['gpu']=load(U/'models/pilot/frozen.json')
    data=dict(when=stamp(),parity=load(OUT/'parity.json'),costs=costs,engineering=changes,
              tests=['preflight, actual, independent reader and FULL, both acts by room',
              'uniform ties, threshold equality, slot shuffling, hidden data, resets, listener, projections, nonfinite',
              'middle restart for eight updates per seed, separate quarter retrain seed one'],
              errors=['preflight1 old auxiliary reader only exported act2, live2 reads both',
               'smoke2 missing generic snapshot boss in act2, use currently visible od boss',
               'takeover initial worker import collision before any run, isolated labels8 name'])
    kernels=['world.py','public8.py','scoring.py','draw.py','single.py','single_build.py','active.py','adapter.py','labels8.py',
             'model8.py','read_world.py','branch.py','harvest.py','train8.py','keys8.py']
    protocol=dict(locked=stamp(),base=BASE,start=T0,deadline=DUE,stop_jobs=34500,
        parent=digest(CFG_FILE),source={k:digest(E/k) for k in kernels},backend=binaries(),
        registry=digest(U/'reservation.json'),world=load(U/'build.json')['binary'],
        initial=load(OUT/'registration.json')['warm'],train=CFG,step_rule='min(8192,max(512,ceil(12 * training active battles / 120)))',
        N_R=[.8,.2],mixed='natural prospective roots, no static floor 15/30-only donors',training_block=[128,39*40,12],
        active=['4 A quartets + 12 B singletons + 3 C quartets per unit, 18 ordinary 12 elite 10 boss',
                'unique B content across all training blocks, collapsed C rejected, no substitutions across types',
                'exclude incomplete active groups in full, single key, natural branch counterfactuals one origin only',
                'fold size 4 + 4 or 8 + 8, N, panel A prioritized, B and C every fourth unit'],
        validation='new L-only dev and panel domains. Diagnostic four-way complete branches in a reserved world set.',
        comparison=['P-L primary','P-F mechanism','F-L T-P T-L exploratory'],bootstrap=[20261220,20000],
        budget=dict(training_window='target at least 19800 s when feasible, adapt with time, throughput and space only',
            due=36000,hold=1500,initial_four=6000,initial_single=1500,rate=costs['takeover']['plan'],
            confirm='floor64((available minus 180 seconds tail/reverse)/4 * pilot safe rate). Lock before first run.'),
        progress=[[.6,.3,.1],[.3,.35,.35],[0.,0.,1.]],threshold=.5,actions=2500,
        failure='no substitution, unknown for unverified or capped outcome. Quarantine faulty blocks before use.',
        scope='No use of confirmation worlds for optimization. No promotion, push or OL1.')
    put(OUT/'pilot.json',data)
    put(OUT/'protocol.json',protocol)
    print('pilot sealed',probes,changes,stamp())
if __name__=='__main__':
    CFG_FILE=R/'configs/rep-outer-official.json'
    main()
