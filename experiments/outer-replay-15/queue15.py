"""Freeze every path and every corresponding native task before the first label."""
from lab15 import *
from search15 import *
from rp_native12 import roster,find,makeq,files,done
from itertools import zip_longest

def directory(tag):return JOB/'pred'/(tag+'.json.gz')
def collect(tag,count):
    spec=fast(directory(tag))
    assert spec['roster']==pin(roster(tag)) and spec['weights']==sha(RES/'weights.csv')
    p=read(PLAN)
    out=[]
    for a in spec['items']:
        seed=a['seed']
        slot=p['slots'][str(seed)]
        if slot['pos']>=count:continue
        n=slot['depth']
        id=f'{seed}_{tag}_d{n}'
        u=find(id)
        assert sig(u)==a['input'] and slot['role']==tag and slot['act']==u['act']
        enemies=slot['regions'][u['region']]
        assert u['target']==[e['enemy'] for e in enemies]
        with np.load(open_pin(a['ref']),allow_pickle=False) as data:
            y=data['path']
            assert np.array_equal(y,select(n,data['pred']))
        union=[sorted(set(y[:,:,i,:].ravel().tolist())) for i in range(2)]
        assert list(map(len,union))==a['union']
        out.append(dict(seed=seed,id=id,tag=tag,act=u['act'],pos=slot['pos'],order=slot['order'],input=sig(u),
                    prediction=a['ref'],depth=n,enemies=enemies,uniform=slot.get('uniform',[]),union=union))
    assert [o['seed'] for o in out]==[v['seed'] for v in fast(roster(tag))['meta'][:count] if v['status']=='accepted']
    return out
def arrange(groups,budget):
    matrix=set()
    for act in (1,2):
        candidates=sorted((x for x in groups[0] if x['act']==act),key=lambda x:x['order'])
        matrix.update(x['seed'] for x in candidates[:budget//2])
    return [dict(x,matrix=x['seed'] in matrix,paths=[list(range(64)) if x['seed'] in matrix else
                    sorted(set(v+x['uniform'])) for v in x['union']]) for pair in zip_longest(*groups) for x in pair if x]
def planned(panel):return 8*sum(len(a) for x in panel for a in x['paths'])
def freeze(g,panel,anchors):
    assert not (JOB/'samples'/g).exists()
    tasks=[];keys=set();actors=set()
    for x in panel:
        u=find(x['id'])
        for a,enemy in enumerate(x['enemies']):
            moves=[decode(i,x['depth']) for i in x['paths'][a]]
            for fold in enemy['folds']:
                tag=fold['tag']
                for k,(key,actor) in enumerate(fold['pairs']):
                    q,b=makeq(u,moves[0],enemy['enemy'],'full',tag,k)
                    assert (str(q['key']),b)==(key,actor) and key not in keys and actor not in actors
                    keys.add(key);actors.add(actor)
                for i in range(0,len(moves),4):
                    tasks.append(dict(id=x['id'],seed=x['seed'],enemy=enemy['enemy'],g=g,n=4,arms='N',
                                      moves=moves[i:i+4],tag=tag))
    assert len(tasks)==len(set(map(sig,tasks))) and sum(len(t['moves'])*4 for t in tasks)==planned(panel)
    print('freeze',g,len(panel),len(tasks),planned(panel),elapsed(),flush=True)
    put5(files(g),dict(phase=g,worlds=panel,tasks=tasks,planned=planned(panel),anchors=anchors,at=now().isoformat(),
                        partition=sha(PLAN),policy=sha(POLICY),hardware=sha(JOB/'stage8b/backend.json')))
def pilot():
    if not files('pilot').exists():
        tags=['PT','PF']
        freeze('pilot',arrange([collect(g,10) for g in tags],0),[pin(directory(g)) for g in tags])
