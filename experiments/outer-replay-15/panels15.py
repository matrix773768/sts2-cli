"""Rebuild panels from compact native receipt rows. No use of scores to impute missing damage."""
from lab15 import *
from queue15 import *
from spec15 import *
from itertools import combinations
from collections import Counter,defaultdict
from rp_pool12 import SOURCE
from rp_lock15 import cold
import check15

SENT=-32768
def kinds(u):
    return [c['kind'] for c in u['start']['deck']]
def describe(u):
    return dict(seed=u['seed'],start=u['start'],act=u['act'],region=u['region'],target=u['target'],
            rewards=[dict(floor=m['floor'],offers=m['offers'],stored=[q['stored'] for q in m['options']])
                     for m in u['menus']],origin=u['ref']['sha256'],native=sig(u['native']),input=sig(u))
def sampled(phase):
    plan=fast(files(phase));rec=fast(done(phase))
    assert rec['lock']==pin(files(phase)) and plan['at']<=rec['time']
    assert len(rec['items'])<=len(plan['tasks'])
    ids={x['id']:x for x in plan['worlds']}
    vals={};book=[];totals=Counter()
    for i,item in enumerate(rec['items']):
        t=plan['tasks'][i];v=item['audit'];f=item['ref']
        assert v['task']==sig(t)
        x=ids[t['id']]
        assert t['seed']==x['seed'] and t['n']==4 and t['g']==phase and t['arms']=='N'
        (e,enemy),=[(j,q) for j,q in enumerate(x['enemies']) if t['enemy']==q['enemy']]
        (h,fold),=[(j,b) for j,b in enumerate(enemy['folds']) if b['tag']==t['tag']]
        z=fast(open_pin(f))
        d=dict(index=i,world=x['seed'],enemy=e,fold=h,task=v['task'],receipt=f['sha256'],retries=len(item['retries']))
        if 'partial' in v:
            book.append(dict(d,status='unresolved',partial=v['partial']))
            continue
        assert z['t']==t and len(z['rows'])==len(t['moves'])*4
        trace=[];raw=[]
        for j,r in enumerate(z['rows']):
            a,k=divmod(j,4);p=encode(t['moves'][a])
            assert (r['a'],r['k'],r['h'])==(a,k,'N') and p in x['paths'][e]
            assert [r['key'],r['actor']]==fold['pairs'][k]
            assert r['net']==r['start']-r['end'] and (r['won'] or r['end']==0)
            key=(x['seed'],e,h,p,k)
            assert key not in vals and SENT<r['net']<32768
            vals[key]=(r['net'],1-r['won'])
            raw.append(list(vals[key]))
            trace.append((r['key'],r['actor'],r['cache'],r['proof']))
        assert sig(trace)==v['digest'] and raw==item['obs'][0]
        totals.update(v['counts'])
        book.append(dict(d,status='full',digest=v['digest'],payload=z['payload']['sha256'],**v['counts']))
    assert len(vals)==rec['metrics']['total']['battles']==totals['battles']
    assert all(totals[k]==rec['metrics']['total'][k] for k in totals)
    return plan,rec,vals,book

def panel(tag,plan,vals):
    rows=sorted((q for q in plan['worlds'] if q['tag']==tag),key=lambda x:x['seed'])
    n=rows[0]['depth'];width=4**n
    shape=(len(rows),2,2,width,4)
    damage=np.full(shape,SENT,'<i2');dead=np.full(shape,-1,'i1')
    wanted=np.zeros((len(rows),2,width),bool)
    pred=[];pick=[];inputs=[];deck=[];cap=[];foes=[];novel=[];dup=[]
    pairs=set(map(tuple,fast(RES/'training_pairs.json.gz')['pairs']))
    for i,q in enumerate(rows):
        u=find(q['id'])
        assert sig(u)==q['input'] and len(u['native'])==(84 if n==3 else 1364)
        inputs.append(describe(u));deck.append(len(u['start']['deck']));cap.append(u['start']['max']);foes.append(u['target'])
        with np.load(open_pin(q['prediction']),allow_pickle=False) as f:
            z=f['pred'];a=f['path']
            assert np.array_equal(a,select(n,z))
            pred.append(z);pick.append(a)
        start=kinds(u);d=set(start);unseen=any(t not in pairs for t in combinations(sorted(start),2))
        unknown=[];repeat=[]
        for m in product(range(4),repeat=n):
            add=[b['options'][x]['stored']['kind'] for b,x in zip(u['menus'],m) if x!=3]
            unknown.append(unseen or any(t not in pairs for t in combinations(sorted(add),2)) or
                           any(tuple(sorted((k,c))) not in pairs for k in add for c in d))
            repeat.append(len(set(add)-d)<len(add))
        novel.append(unknown);dup.append(repeat)
        for e,paths in enumerate(q['paths']):
            assert sorted(set(a[:,:,e,:].ravel()))==q['union'][e]
            for p in paths:
                wanted[i,e,p]=True
                for h in range(2):
                    for k in range(4):
                        v=vals.get((q['seed'],e,h,p,k))
                        if v is not None:damage[i,e,h,p,k],dead[i,e,h,p,k]=v
    assert np.array_equal(damage==SENT,dead<0)
    result=dict(world=[r['seed'] for r in rows],act=[r['act'] for r in rows],matrix=[r['matrix'] for r in rows],
                uniform=[r['uniform'] for r in rows],size=deck,cap=cap,enemy=foes,pred=pred,path=pick,
                loss=damage,dead=dead,planned=wanted,novel=novel,duplicate=dup,methods=list(DEPTHS[n]),
                models=MODELS[n],seeds=SEEDS)
    axes=dict.fromkeys(('world','act','matrix','size','cap'),['world'])
    axes.update(uniform=['world','draw'],enemy=['world','enemy'],pred=['world']+masks(n)['pred'],
                path=['world']+masks(n)['path'],loss=masks(n)['loss'],dead=masks(n)['dead'],planned=['world','enemy','path'],
                novel=['world','path'],duplicate=['world','path'],seeds=['init'],methods=['method'],models=['model'])
    assert set(axes)==set(result)
    return {k:np.asarray(v) for k,v in result.items()},inputs,dict(axes=axes,missing={'loss':SENT,'dead':-1},
          enemy=['elite','boss'],fold=['A','B'],key=[0,1,2,3],node='depth 1..n then ascending base4',skip=3,
          novel='any unseen pair of kinds, including two copies',duplicate='takes an existing or repeated kind')
def archive(phase,publish_outputs):
    plan,rec,vals,book=sampled(phase)
    tags=['T','F'] if phase=='confirm' else ['PT','PF']
    data={};nobs=0;total=0;origin=[];profiles={}
    for tag in tags:
        obj,info,axes=panel(tag,plan,vals)
        nobs+=int((obj['dead']>=0).sum());total+=int(obj['planned'].sum())*8
        data[tag[-1]]=obj
        if publish_outputs:
            array(tag+'.npz',obj)
            emit(tag+'-inputs.json.gz',info);emit(tag+'-axes.json',axes)
        a,b=fast(directory(tag)),fast(cold(tag))
        assert a['weights']==b['weights']==sha(RES/'weights.csv')
        assert [x['ref'] for x in a['items']]==[x['ref'] for x in b['items']]
        roster0=fast(roster(tag))
        lives=fast(SOURCE/tag/'manifest.json.gz')
        for x,y in zip(roster0['meta'],lives['items'],strict=True):
            assert x['seed']==y['seed']
            origin.append(dict(x,selected_slot=x['pos']<(read(DOSE)['slots'] if phase=='confirm' else 10),
                               digest_origin=y.get('file',{}).get('sha256'),origin_s=y.get('wall')))
        profiles[tag]=dict(source=lives['stats'],window_s=roster0['wall'],roster=sha(roster(tag)),hot=a,cold=b)
    assert nobs==len(vals) and total==plan['planned']
    if publish_outputs:
        table('worlds.csv',origin)
        emit('proofs.json.gz',dict(batch=pin(done(phase)),items=book,metrics=rec['metrics'],questions=rec['lock']))
        emit('inference.json.gz',profiles)
    return data,rec,profiles
