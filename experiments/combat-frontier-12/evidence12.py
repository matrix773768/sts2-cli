"""A small public resource planner and separately priced native continuations."""
from lab12 import *
from contracts12 import Contract,Book,align
from questions12 import queries,alive
import net12 as net
import numpy as np
from itertools import combinations
from functools import lru_cache
def address(b):return hashlib.sha256(orjson.dumps(b,option=orjson.OPT_SORT_KEYS)).hexdigest()
def basic(c):
    k=c['kind'];t=c['target']
    if k not in ('StrikeIronclad','DefendIronclad','Anger','IronWave','Bash','TwinStrike','Thunderclap','PommelStrike','ShrugItOff'):return None
    return (k,c['cost'],c['damage'],c['block'])
def forecast(b):
    # Project a five-card draw onto counts of standard attacks and blocks.
    # Unmodelled cards are inert. Never extrapolate the certified subset.
    q=queries(b)[0]
    if q.target>=len(b['enemies']) or b['choice']:return
    e=b['enemies'][q.target]
    if not alive(e):return
    top=b['top'][:5];bag=b['bag'];n=sum(x for c,x in bag);take=5-len(top)
    if n<take:return
    pw=dict(b['powers']);v=dict(e['powers']);strength=pw.get('Strength',0)
    atk=sum(x['attack'][0]*x['attack'][1] for x in b['enemies'] if x['attack'] and alive(x))
    arm=b['max_energy']
    count=[0,0,0];known=[0,0,0];strict=True
    for c,m,arr in [(c,m,count) for c,m in bag]+[(c,1,known) for c in top]:
        kind=c['kind']
        i=0 if kind=='StrikeIronclad'else 1 if kind=='DefendIronclad'else 2
        arr[i]+=m
        strict &= i<2 and not c['level'] and c['cost']==1 and not c['cost_modifiers'] and not c['enchantments'] and c['affliction']=='None'
    strict=bool(strict and not b['powers']and not b['hand'] and not b['top']and not b['bottom']
        and all(k in ('BurningBlood','NutritiousOyster')for k,_ in b['relics'])and len(b['enemies'])==1
        and e['kind']=='MonsterId("Nibbit")' and not (set(v)-{'Vulnerable'}) and e['hp']>6 and not e['block']and arm==3)
    hit=max(0,int((6+strength)*(.75 if pw.get('Weak',0)else 1)*(1.5 if v.get('Vulnerable',0)else 1)))
    block=max(0,int((5+pw.get('Dexterity',0))*(.75 if pw.get('Frail',0)else 1)))
    mass=math.comb(n,take)
    sol=plan(tuple(count),tuple(known),take,arm,hit,block,e['hp'],e['block'],atk)
    assert sum(row[0] for row in sol)==mass
    def weighted(i):return sum(row[0]*row[i] for row in sol)/mass
    return dict(prob=weighted(1),moment=weighted(2),payment=weighted(3),strict=strict,coverage=1.,
        unresolved=0. if strict else 1.,paths=sol,den=mass,version=12,target=q.target,unit='event')
@lru_cache(12000)
def plan(count,known,take,arm,d,g,hp,barrier,attack):
    out=[]
    for i in range(min(take,count[0])+1):
        for j in range(min(take-i,count[1])+1):
            r=take-i-j
            if r>count[2]:continue
            mass=math.prod(math.comb(n,k)for n,k in zip(count,(i,j,r)))
            hand=(i+known[0],j+known[1])
            possible=[]
            for a in range(min(3,arm,hand[0])+1):
                damage=max(0,a*d-barrier)
                if damage>=hp:continue
                b=min(3-a,arm-a,hand[1])
                if damage>=6 and b*g>=5:possible.append((b*g,a,b))
            best=max(possible,default=(0,0,0))
            out.append((mass,int(bool(possible)),best[0],max(0,attack-g*min(arm,3,hand[1])),i,j,best[1],best[2]))
    return tuple(out)
def descriptors(b):
    q=queries(b)[0]
    return Contract(address(b),str((q.target,b['enemies'][q.target]['kind'])),'C','one',q.stop,'feasible','event',
                    'higher',q.policy,'native draw',(q.damage,q.block,q.reserve,q.depth))
def design(b,price,hp1,p,rec,sim,mode,fusion):
    wantP=mode in ('both','planning');wantS=mode in ('both','simulation')
    if rec and (rec.get('state'),rec.get('version'),rec.get('target'),rec.get('unit'))!=(address(b),12,queries(b)[0].target,'event'):
        raise ValueError('misbound public plan')
    if sim:
        if (sim['state'],sim['origin'],sim['unit'],sim['policy'],sim['depth'],sim['stream'])!=(address(b),'C1','HP','por0',1,'sim12'):
            raise ValueError('misbound native sample')
    haveP=bool(wantP and rec);haveS=bool(wantS and sim)
    if mode=='none' or (mode=='metadata'and not(rec or sim))or mode!='metadata'and not(haveP or haveS):return None
    # Only certified matching demand may be expressed as an estimator residual.
    aligned=False
    if haveP and rec['strict']:
        a=descriptors(b)
        rhs=Contract(rec['state'],str((rec['target'],b['enemies'][rec['target']]['kind'])),'C','one','pre-reveal live prefix','feasible',
            rec['unit'],'higher','existential no potion','native draw',(6,5,0,3),rec['version'])
        aligned=align(a,rhs)
    raw=rec['prob'] if haveP else 0.
    if aligned and fusion=='residual':raw-=p
    # Different continuation (por0) and a simplified defense projection are separate features.
    return [1.,price/80,hp1/80,p,b['hp']/80,float(bool(rec) and (wantP or mode=='metadata')),
        float(bool(sim) and (wantS or mode=='metadata')),float(aligned),raw,rec['moment']/15 if haveP else 0.,
        rec['payment']/25 if haveP else 0.,sim['hp']/80 if haveS else 0.,float(sim['terminal'])if haveS else 0.,
        min(sim['steps']*.05,4)if haveS else 0.]
def features(m,bs,deck):
    with net.torch.inference_mode():
        r=net.run(m,bs,net.static(deck))
        return np.stack([(r['mu'][:,0]*80).numpy(),(r['z'][:,0,2]*80).numpy(),r['f'][:,0,0].numpy()],1)
def calc(base,x,beta,fusion):
    if x is None:return base
    return (base if fusion=='residual' else 0)+np.dot(x,beta)
def load(tag='KB_120_full'):
    folder=W/'models'/tag
    rec=read(folder/'run.json')
    assert digest(folder/'value.pt')==rec['sha']
    model=net.Model(**rec['cfg']['arch'])
    model.load_state_dict(net.torch.load(folder/'value.pt',map_location='cpu',weights_only=True))
    return model.eval()
def cases(g,m):
    from native12 import battle
    out=[]
    for path in sorted((W/f'external/{g}').glob('*')):
        src=read(path);v=read(W/f'natural/{g}'/path.name)
        assert v['tape']==src['tape']
        sim={y['state']:y for c,y in src['records']}
        boards=[r['c']for r in v['records']]
        if not boards:continue
        score=features(m,boards,battle(v['id'])['public']['deck'])
        for i,b in enumerate(boards):
            s=address(b);a=forecast(b)
            if a:a['state']=s
            x=sim.get(s);y=boards[i+1]['hp'] if i+1<len(boards) else v['full']['end']
            out.append(dict(id=v['id'],b=b,plan=a,sim=x,yp=[v['full']['end'],y],base=score[i].tolist()))
    return out
def fit():
    m=load()
    dev=cases('dev',m);train=cases('train',m)
    print('calibration',len(train),len(dev))
    stats={};modes={}
    for mode in ('none','metadata','planning','simulation','both'):
        for fusion in ('direct','residual'):
            def fe(r):return design(r['b'],*r['base'],r['plan'],r['sim'],mode,fusion)
            valid=[r for r in train if fe(r)is not None]
            if not valid:
                assert mode=='none';beta=np.zeros((14,2))
            else:
                xx=np.array([fe(r)for r in valid])
                yy=np.array([r['yp'] for r in valid],float)
                if fusion=='residual':yy-=np.array([r['base'][:2]for r in valid])
                beta=np.linalg.solve(xx.T@xx+np.eye(xx.shape[1])*2.,xx.T@yy)
            y=np.array([r['yp']for r in dev])
            pred=np.array([calc(np.array(r['base'][:2]),fe(r),beta,fusion) for r in dev])
            tag=mode+'_'+fusion
            stats[tag]=[len(valid),sum(fe(r)is not None for r in dev),*abs(y-pred).mean(0)]
            modes[tag]=beta
            for r,v in zip(dev,pred):r[tag]=v
    print(stats,flush=True)
    save(W/'evidence/fit.gz',dict(train=train,dev=dev))
    save(W/'evidence/beta.json',dict(stats=stats,modes=modes))
if __name__=='__main__':fit()
