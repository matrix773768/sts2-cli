"""Commit choices on CPU before exposing any real validation labels."""
from domain12 import *
from rp_learn12 import *
from rp_select12 import HELD,freeze,seq,files
from stats12 import select,triple
PREDICTIONS=MODEL/'predictions.json.gz'
def views(u,replace):
    data=[]
    for moves in seq(len(u['menus'])):
        m=len(moves)
        if replace:
            # Replace every field outside this decision, including every later menu.
            v=dict(seed=-1,owner=-1,role='counterfactual',origin='unknown',tape=[],start=deepcopy(u['start']),
                   menus=[dict(options=[dict(stored=o['stored'],uid='masked') for o in item['options']]) for item in u['menus']])
            v['menus']+=[{'invalid_future':True} for _ in range(4)]
            v['start']['instances']=[]
            for k in ('boss','floor','hp','pos','moves','phase'):v['start'][k]=None
        else:v=u
        data.append(view(v,moves))
    return data
def panel(z,transfer,replace):
    inputs=[];trace=[]
    for q in z['transfer' if transfer else 'held']:
        u=find(q['id'])
        assert sig(u)==q['digest']
        if transfer:
            for d in range(1,4):
                v=find(q['id'][:-1]+str(d))
                assert v['menus']==u['menus'][:d] and v['start']==u['start']
                inputs.extend((s,q['enemy']) for s in views(v,replace))
        else:
            assert len(u['menus'])==1 and len(q['enemies'])==2
            states=views(u,replace)
            inputs.extend((s,e) for e in q['enemies'] for s in states)
        trace.append(dict(id=q['id'],count=len(inputs)))
    return inputs,trace
def models(transfer):
    arms=[V7,CARD] if transfer else [V7]+sorted(fast(DATASET)['arms'])
    for arm in arms:
        for seed in RUNS:
            net=load(seed) if arm==V7 else read_best(weights(seed,arm))
            yield arm,net
def compute(z,transfer,replace=False):
    qs=z['transfer' if transfer else 'held']
    if not qs:return {}
    inputs,trace=panel(z,transfer,replace)
    digest=sig([sig(q) for q in inputs])
    pack=batch(inputs,'cpu')
    outputs={};weights_used={}
    for arm,net in models(transfer):
        weights_used.setdefault(arm,[]).append(fingerprint9(net))
        outputs.setdefault(arm,[]).append(pred(net,pack).reshape(len(qs),-1))
    rows=[]
    for j,q in enumerate(qs):
        values={k:[item[j].tolist() for item in runs] for k,runs in outputs.items()}
        if transfer:
            options={k:[triple([p[:4],p[4:20],p[20:]]) for p in scores] for k,scores in values.items()}
        else:
            values={k:np.array(a).reshape(3,2,4).tolist() for k,a in values.items()}
            options={k:select(a) for k,a in values.items()}
        rows.append(dict(question=q,hp=values,options=options))
    return dict(rows=rows,weights=weights_used,input=digest,layout=sig(trace))
def publish():
    gate()
    assert now()<PRED and not any((JOB/'samples'/g).exists() for g in ('A','B','TA','TB'))
    configure('cpu')
    z=fast(HELD)
    if not PREDICTIONS.exists():
        receipt=fast(FIT)
        assert receipt['inputs']==pin(DATASET)
        for r in receipt['rows']:open_pin(r)
        outputs={}
        for tr in (False,True):
            a=compute(z,tr)
            b=compute(z,tr,True)
            assert a==b
            outputs['transfer' if tr else 'main']=a
        put5(PREDICTIONS,dict(**outputs,fit=pin(FIT),source=pin(HELD),prior=pin(DOSE),
             locked=now().isoformat(),replacement=True,policy=sha(POLICY)))
    d=fast(PREDICTIONS)
    assert d['source']==pin(HELD) and d['fit']==pin(FIT)
    main=[dict(q,enemy=e) for q in z['held'] for e in q['enemies']]
    prior=z['prior'].copy()
    for g in ('A','B','TA','TB'):
        data=main if len(g)==1 else z['transfer']
        if not data:continue
        if not files(g).exists():
            freeze(g,data,prior,[pin(PREDICTIONS),pin(HELD),pin(RULE),pin(FIT)],dict(predictions=pin(PREDICTIONS)))
        prior.append(g)
    print('locked',pin(PREDICTIONS),len(main),len(z['transfer']),flush=True)
if __name__=='__main__':publish()
