"""Lock acquisition and plan choices before labels. Python planning does not call either executable."""
from turn_model import *
GROUPS=('basic','low','level','extra','cold','rotate')
ARMS=('print','additive','single','chain','alias','early','no_growth')
def setup(seed,per):
    # Sorted names, only face values, relative hand order and known ability id govern predictions.
    import tabletop as domain
    deck=js(GAME/'deck.json')
    cases=[];rng=np.random.default_rng(seed)
    def sample(names,k):return rng.choice(sorted(names),k,replace=False).tolist()
    def rn(a,b):return int(rng.integers(a,b+1))
    for field in GROUPS:
        for rep in range(per):
            x=[rn(2,4),rn(20,76),rn(0,14),rn(0,6),rn(0,5),rn(0,4),rn(0,5),rn(0,8),3*rn(0,1)]
            mixed=domain.TRAIN+domain.OTHER
            if field=='basic':
                h=sample(domain.TRAIN,6)
                x[4:]=[0]*5
                kind=rn(4,8)
                x[kind]=3
            elif field=='low':
                h=sample(mixed,6)
                x[1]=rn(2,16);x[2]=rn(0,6)
            elif field=='level':
                h=sample(mixed,6)
                x[5]=rn(1,5);x[7]=rn(3,9)
            elif field=='extra':
                es=[j for j in mixed if deck[j][4]]
                h=sample(es,3)+sample([j for j in mixed if j not in es],3)
                rng.shuffle(h)
                x[6]=rn(2,6);x[7]=rn(3,9);x[8]=3
            elif field=='cold':h=sample(domain.OTHER,6)
            else:
                h=sample(domain.BUFF,2)+sample(mixed,4)
                rng.shuffle(h)
                x[0]=rn(3,5);x[4:]=[rn(0,2),rn(0,2),rn(0,2),rn(0,3),3*rn(0,1)]
            assert len(set(h))==6
            names=[j+'+'*rn(0,1)for j in h];cards=[deck[i]for i in names]
            ids=[0,1,2];picks=[ids]+[ids+[k]for k in range(3,6)]
            sets=[[cards[j]for j in z]for z in picks]
            t=rn(6,23)
            serial=100*seed+len(cases)
            commands=[domain.cmd(serial,w,x)for w in sets]
            cases.append(dict(group=field,rep=rep,seed=serial,x=x,threshold=t,names=names,hands=sets,commands=commands))
    return cases
def pick_one(routes):
    # Equal predicted utility, fewer actions first, then smallest public instance number.
    return min(routes,key=lambda k:(-routes[k][0],len(k),k))
def recommend(routes):
    actions=[pick_one(r)for r in routes]
    values=[r[a][0]for r,a in zip(routes,actions)]
    best=int(np.argmax(values))
    return best,actions,values
def weights(arm):
    m=js(GAME/('learned1.json'if arm=='early'else'learned4.json'))['chosen']
    if arm=='alias':m['effects'][1]=[1,1,1]
    if arm=='no_growth':m['buff']={}
    return m
def make(name,seed,per):
    out=GAME/name
    assert name in ('mini','test','locked')
    cases=setup(seed,per)
    a=put(out/'public.gz',cases)
    preds={};seconds={}
    for arm in ARMS:
        t=time.perf_counter()
        m=weights(arm)
        # The alias explanation must be tied on the ENTIRE training set.
        if arm=='alias':
            for _,c,x,_,_,y in unpack(GAME/'examples.gz'):
                assert advance(x,c,m,'chain')[:8]==tuple(y)
        mode=arm if arm in ('print','additive','single')else 'chain'
        pred=[]
        for task in cases:
            routes=[solve(task['x'],w,task['threshold'],m,mode) for w in task['hands']]
            pred.append([recommend(routes),routes])
        preds[arm]=put(out/(arm+'.gz'),pred)
        seconds[arm]=time.perf_counter()-t
        safety()
    put(out/'timing.json',seconds)
    files=['tabletop.py','turn_model.py','turn_forecast.py','turn_score.py']
    print(put(out/'lock.json',dict(public=a,files={k:fh(k)for k in files},examples=fh(GAME/'examples.gz'),models={i:fh(GAME/f'learned{i}.json')for i in [1,4]},arms=preds,seed=seed,per=per,n=len(cases))),seconds)
if __name__=='__main__':
    with job('turn-forecast-'+sys.argv[1]):make(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
