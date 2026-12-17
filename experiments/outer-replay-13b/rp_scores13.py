"""All prediction rows and decisions locked before generating any held-out outcome keys."""
from lab13b import *
from rp_fit13 import FIT13,ORDER
from rp_predict12 import panel,read_best,select,triple,configure,batch,pred,fingerprint9,load,RUNS,find,views
from rp_fights13 import files,freeze
import numpy as np
import torch
PREDICTIONS=JOB/'model/predictions.json.gz'
HELD=JOB/'design/unscored.json.gz'
def models():
    done=fast(FIT13);z=fast(ORDER)
    assert done['order']==pin(ORDER)
    inventory={};old=fast(OLD12/'model/predictions.json.gz')
    for ref in done['runs']:
        item=fast(open_pin(ref));key=item['meta']
        assert key['input']==pin(ORDER) and key['steps']==4499 and key['exposures']==143968
        assert key['labels']==key['distinct'] and item['curve'][-1]['step']==4499
        inventory[key['menus'],key['seed']]=item
    for n in z['sizes']:
        for seed in RUNS:
            row=inventory.pop((n,seed))
            ck=torch.load(open_pin(row['last']),weights_only=True,map_location='cpu')
            net=load(seed)
            assert fingerprint9(net)==row['meta']['initial']
            net.load_state_dict(ck['net'])
            assert fingerprint9(net)==row['hash']
            yield str(4*n),seed,net.eval()
    assert not inventory
    for name in ['V7','Natural-Card','Mix-Card']:
        for j,seed in enumerate(RUNS):
            net=load(seed) if name=='V7' else read_best(OLD12/'model'/str(seed)/name)
            assert fingerprint9(net)==old['main']['weights'][name][j]
            yield name,seed,net.eval()
def calculate(replace):
    configure('cpu')
    z=fast(HELD)
    output={};pack={};weights={}
    for k in ('held','transfer'):
        x,t=panel(z,k=='transfer',replace)
        assert x
        pack[k]=batch(x,'cpu')
        output[k]=dict(input=sig([sig(v) for v in x]),layout=sig(t),rows=[dict(q=q,hp={},actions={}) for q in z[k]])
    for arm,seed,net in models():
        weights.setdefault(arm,[]).append(fingerprint9(net))
        for name,query in pack.items():
            rows=output[name]['rows']
            for r,s in zip(rows,pred(net,query).reshape(len(rows),-1),strict=True):
                if name=='held':
                    v=s.reshape(2,4)
                    act=dict(common=int(v.mean(0).argmin()),separate=v.argmin(1).tolist())
                else:
                    v=s;act=triple((v[:4],v[4:20],v[20:]))
                r['hp'].setdefault(arm,[]).append(v.tolist())
                r['actions'].setdefault(arm,[]).append(act)
                assert len(r['hp'][arm])==1+RUNS.index(seed)
        print('cold',replace,arm,seed,flush=True)
    return dict(data=output,weights=weights,source=pin(HELD),rule=pin(RULE),fit=pin(FIT13),policy=sha(POLICY))
def validate():
    lock=fast(PREDICTIONS)
    assert calculate(True)==lock['predicted']
    print('full prediction and action recheck OK',flush=True)
def lock():
    gate(2200000000)
    assert not any((JOB/'samples'/k).exists() for k in ['A','B','TA','TB'])
    for k,h in read(RULE)['scripts'].items():assert sha(HERE/k)==h
    if not PREDICTIONS.exists():
        fresh=calculate(False)
        assert fresh==calculate(True)
        put5(PREDICTIONS,dict(predicted=fresh,locked=now().isoformat(),replacement=True))
    z=fast(HELD);locked=fast(PREDICTIONS)
    assert locked['predicted']['source']==pin(HELD) and locked['predicted']['fit']==pin(FIT13)
    prior=['PN','PS','PT']+(['K1'] if read(RULE)['count']['train'] else [])
    for g in ['A','B','TA','TB']:
        rows=[dict(t,enemy=e) for t in z['held'] for e in t['enemies']] if len(g)==1 else z['transfer']
        anchors=[pin(x) for x in [PREDICTIONS,HELD,RULE,FIT13]]
        if not files(g).exists():freeze(g,rows,prior,anchors,dict(predictions=pin(PREDICTIONS)))
        assert fast(files(g))['questions']==rows and fast(files(g))['anchors']==anchors
        prior.append(g)
if __name__=='__main__':
    if sys.argv[1]=='lock':lock()
    else:validate()
