"""Frozen CPU scoring matches RP13B query layout exactly. No outcome labels used here."""
from codec14 import *
def eval_packs():
    return [cached(k)[0] for k in ['held','transfer']]
def predictions(net,packs):
    a,b=[r.pred(net,v).astype('<f4') for v in packs]
    return a.reshape(117,2,4),b.reshape(23,2,84)
def warm():
    safe()
    r.configure('cpu')
    packs=eval_packs()
    prev=[]
    for k in ('held','transfer'):
        with np.load(LAST/(k+'.npz'),allow_pickle=False) as a:
            assert list(a['models'][2:5])==['47984','95968','V7']
            prev.append(a['pred'])
    rows=[]
    for index,seed in enumerate(r.RUNS):
        net=r.load(seed)
        for arm,base in [('V7',4),('47984',2),('95968',3)]:
            t=time.perf_counter()
            if arm!='V7':
                path=HIST13/'model'/arm/str(seed)/'result.json.gz'
                spec=fast(path)
                state=torch.load(open_pin(spec['last']),weights_only=True,map_location='cpu')
                net.load_state_dict(state['net'])
                assert r.fingerprint9(net)==spec['hash']
            dt=time.perf_counter()-t
            a=predictions(net,packs)
            assert all(np.array_equal(z[:,base,index],x) for z,x in zip(prev,a))
            rows.append(dict(name=arm,seed=seed,load_s=dt,total_s=time.perf_counter()-t,weight=r.fingerprint9(net)))
    table('historic_identity.csv',rows)
    print('all 9 old identities, two panels, exact',max(x['total_s'] for x in rows))
