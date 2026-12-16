"""One pre-confirmation sensitivity to sparse feedback. Primary Q and V unchanged."""
from domain6 import *
from rp_learn6 import (DOSE,MODEL,DES,PUBLIC,FROZEN,LABELS,Value,WARM,greedy,ranker,qfit,
    paired,summarize_dev,put5,checked,rollout,deepcopy,fmean,np)
from rp_source6 import BOSSES

AUX=DES/'extra.json.gz'
SIDE=MODEL/'dense.json.gz'
RULE=DES/'sparse-rule.json'

def lock():
    assert not PUBLIC.exists() and not (DES/'submitted.json.gz').exists()
    print(put5(RULE,dict(at=now().isoformat(),basis='paired first two keys: 22/1170, only one training donor with wins',
        primary='Q minus V unchanged',extra=['Qr','Qcold','V0','resource'],
        method='pointwise within-key and enemy: when both lost, signed rank times 0.1. Keep original uncertainty weights. Same Q design.',
        test='same formal 16 keys, no refit. V ranking on unique confirmed outcomes, plus two-menu interaction audit.',
        code=sha(HERE/'rp_aux6.py'))))

def enrich(pairs):
    data=deepcopy(pairs)
    for r in data:
        values=[paired(r['seed'],seq) for seq in r['options']]
        for l in r['labels']:
            diff=[]
            for a,b in zip(values[l['a']],values[l['b']],strict=True):
                assert (a['actor'],a['key'],a['enemy'])==(b['actor'],b['key'],b['enemy'])
                diff.append(int(a['won'])-int(b['won']) if a['won'] or b['won']
                            else .1*((a['z']>b['z'])-(a['z']<b['z'])))
            l['delta']=fmean(diff)
    return data

def fit_and_lock():
    rule=read(RULE)
    assert rule['code']==sha(HERE/'rp_aux6.py')
    assert not (DES/'submitted.json.gz').exists()
    c=time.process_time()
    cfg=read(FROZEN)
    warm=Value(read(WARM)['model'])
    pairs=read(LABELS)['pairs']
    train=enrich([r for r in pairs if r['role']=='train'])
    model=qfit(train,warm)
    policies=dict(Qr=ranker(model,warm),Qcold=ranker(cfg['Qcold'],None),V0=greedy(warm),
                  resource=greedy(Value(cfg['resource'])))
    assert list(policies)==rule['extra'] and model['worlds']==cfg['Q']['worlds']
    if not SIDE.exists():
        put5(SIDE,dict(model=model,elapsed=time.process_time()-c,dev=summarize_dev(pairs,{'Qr':policies['Qr']}),
            rule=pin(RULE),training=pin(LABELS)))
    assert model==read(SIDE)['model']
    entries=[]
    for s in read(DOSE)['folds']['held']:
        u=checked(s)
        picks={}
        for name,fn in policies.items():
            seq,trace=rollout(u,fn)
            for j in range(len(seq)):
                # Replace all unopened offers with the first and change hidden records.
                alt=dict(u,menus=u['menus'][:j+1]+[u['menus'][0]]*(len(seq)-1-j),seed=0,tape=[])
                assert rollout(alt,fn)[1][:j+1]==trace[:j+1]
            picks[name]=dict(seq=seq,trace=trace)
        entries.append(dict(seed=s,choices=picks))
    print(put5(AUX,dict(at=now().isoformat(),entries=entries,model=pin(SIDE),original=pin(PUBLIC))))

if __name__=='__main__':
    lock() if sys.argv[1]=='lock' else fit_and_lock()
