from lab10 import *
def lock():
    v=verify('BASE')
    t=get(W/'demo.json')
    runs=[r for f in (W/'labels/demo').glob('*.gz') for r in get(f)['records']]
    assert len(runs)==32 and len(t['tasks'])==8
    plan=dict(labels='Native TREE10 forced through first legal public segment then immediate return. Expected settled HP, defeat zero; no second charge. Plan sensitivity only.',
        targets=dict(train=1024,dev=96,fixed=96,battle=154),minimum='128 training roots, all 32 fixed donors targeted; if less disclose; no post-label world reduction',
        train='first occurrence hard DEV; 512 uniformly hashed roots, up to 512 targeted among remainder on disagreement, reveal, growth, drug or near margin. Training includes Plan and one planner/Fast alternate plus a random remaining action unless menu size <=3 then all. 4 matched worlds. Uniform nested root samples 25/50/100%.',
        dev='12 roots per cell plus remaining natural to 96, stratified random without outcomes. Same training menu rule; 4 new worlds plus second independent 4 on 24 hashed roots. Keep regression cases apart. Also evaluate short fights.',
        fixed='first >=2-commitment regular Plan root per fight with a deterministic early/middle alternation, no disagreement filter; top union 16 independent columns. Aim all eligible encounters. Plan run on a preselected subset of disagreements only, separate table.',
        battle='F9 confirm, all 154. Same Plan menu, only replace final choice on valid comparisons. No fallback for D1E1 gaps. Late singletons retain original. Four equal cells, donor clusters shared across cells, 10000 bootstrap, forward then exact reverse, 10% equal cost, <=20xP. Challenge Plan +0.5 HP with no fewer wins.',
        arms=['N2','N1','N0'],seeds=[0,1,2],online='seed 0 designated before training, same selection method all arms',
        deploy='2 columns of native predeal features, D1E1@6000. No legacy scores. Fixed menu includes all offered legal segments before final Plan truncation. Exact ties lexicographic action sequence.',
        primary='N2-N1 settled HP/whole fixed root, average seeds and paired tickets, 10000 donor bootstrap; positive evidence requires lower>0. Challenge point +.25. Then N2-N0. Half-label challenge N2 half vs full N0 noninferiority -.25, lower bound above margin. Others descriptive.',
        streams='distinct ids 850e12 + partition*1e12 + row*800003 + u*7877; shared first two policy columns from frozen Plan, no label key overlap.',
        pilot=dict(real=len(runs),secondsPer1000=1000*st.mean(y['s']+y['replay'] for y in runs),series=t['cost'],flowMs=t['ns']/1e6,oldMs=t['ref']/1e6),
        experiment='CPU training. Guards same as F9. 4-6 independent workers as RAM allows. Full retained DEV group split by alias; selection and architecture details pinned separately before training.')
    pin('DESIGN',plan,[D/'BASE.json',E/'lock10.py',E/'bridge_f10.py',E/'flow10.py',E/'flows.rs',E/'build10.py',W/'demo.json',H/'rust.json',H/'build/f8/flows.exe',W/'src/flows.rs',H/'build/f8/f5.exe'])
    print(plan['pilot'])
if __name__=='__main__':lock()
