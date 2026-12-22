"""Small prospective deployment on new one-turn roots. No inference-time bridge access."""
from turn_forecast import setup,recommend
from turn_model import *
POLICIES=('face','isolated','direct','active','alias','no-buff','old-prior','calibrated','blank','early','sum')
def readout(arm):
    protocol=js(GAME/'probe/fitted.json')['model']
    effects=js(GAME/'probe/card-local.json')
    rules=js(GAME/'probe/wait.json')
    deck=js(GAME/'deck.json')
    parameters=effects['parameters'];kinds=effects['kinds']
    m=protocol['model'];mode=protocol['mode']
    if arm in ('isolated','direct','alias','sum','early'):
        m=js(GAME/('learned1.json'if arm=='early'else'learned4.json'))['chosen']
        mode={'isolated':'single','direct':'chain','alias':'chain','sum':'additive','early':'chain'}[arm]
        if arm=='alias':m['effects'][1]=[1,1,1]
    if arm=='no-buff':m['buff']={}
    if arm=='face':mode='print'
    if arm in ('face','blank','calibrated','old-prior'):rules={}
    # New count calibration only for forms not seen in single-effect study.
    if arm in ('face','old-prior','blank'):parameters={}
    def play(s,cards,threat):
        pred={}
        def walk(route,x0,status):
            pred[route]=(utility(x0,s,threat),x0[:8])
            if x0[1]==0:return
            for i,row in enumerate(cards,1):
                if str(i)in route:continue
                code=str(row[0]);a=row.copy()
                if code in parameters:a[5]=parameters[code]['count']
                if arm=='blank':a[5]=int(a[2]>0)
                # Prior-only controls use the corrected historical Peck syntax.
                if arm in ('old-prior','face')and row[0]==deck['Peck'][0]:a[5]=3
                pending=[]
                for token in status:
                    size,when,accept_zero=rules[token]
                    match=(kinds[code]in parameters[token]['special']) and (accept_zero or a[1]>0)
                    if match:a[1]=max(0,a[1]-size)
                    if when=='turn'or (when=='once'and not match):pending.append(token)
                if code in rules:pending.append(code)
                if a[1]<=x0[0]:
                    walk(route+str(i),advance(x0,a,m,mode),pending)
        walk('',s,[])
        return pred
    return play
def forecast():
    out=GAME/'locked'
    assert not (GAME/'locked-native').exists()
    cases=setup(731552,96)
    assert len(cases)==576 and len(set(c['seed']for c in cases))==len(cases)
    assert not ({c['seed']for c in cases}&{c['seed']for c in unpack(GAME/'mini/public.gz')})
    assert not ({raw(c['commands'][0][1:])for c in cases}&{raw(c['commands'][0][1:])for c in unpack(GAME/'mini/public.gz')})
    known=put(out/'public.gz',cases)
    preds={};times={};costs={}
    for arm in POLICIES:
        t=time.perf_counter();ctrl=readout(arm);z=[];nodes=0
        for c in cases:
            candidates=[ctrl(c['x'],w,c['threshold'])for w in c['hands']]
            nodes+=sum(len(v)for v in candidates)
            z.append((recommend(candidates),candidates))
        preds[arm]=put(out/(arm+'.gz'),z)
        times[arm]=time.perf_counter()-t;costs[arm]=nodes
        safety()
    files='turn_model.py turn_probe.py tabletop.py turn_confirm.py turn_forecast.py turn_score.py discount.py turn_duration_check.py turn_stats.py'.split()
    heavy='deck.json examples.gz learned4.json learned1.json probe/fitted.json probe/card-local.json probe/wait.json'.split()
    lock=dict(task='three plus one under pressure, v2',seed=731552,n=len(cases),per=96,public=known,files={k:fh(k)for k in files},support={k:fh(GAME/k)for k in heavy},arms=preds,compare=['active','isolated'],measure='achieved native maximum utility, including a legal early kill',paired='resample roots within 6 groups 5000 times',engine=js('native-lock.json')['engines'])
    print(put(out/'lock.json',lock))
    put(out/'timing.json',dict(seconds=times,nodes=costs))
    put('turn-lock.json',dict(lock=fh(out/'lock.json'),**lock))
if __name__=='__main__':
    with job('turn-final-forecasts'):forecast()
