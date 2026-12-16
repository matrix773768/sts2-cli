"""Sharded native FULL N batches, bounded independent readers. No score-dependent dispatch."""
from domain12 import *
from rp_recover12 import find,candidates,roster,ALL,seq
from rp_history12 import KEYS
from rp_pool12 import PLAN,RULE,DOSE,put5
from rp_register7 import fast
import rp_batch8 as native
import rp_audit8 as audit
from rp_query7 import makeq
from concurrent.futures import wait,FIRST_COMPLETED,ProcessPoolExecutor
from collections import Counter
import gc,math
MOVES=[[a] for a in range(4)]
def files(phase):
    return JOB/'design'/f'{phase}-questions.json.gz'
def done(phase):
    return JOB/'batches'/f'{phase}.json.gz'
def initializer():
    native.find=audit.find=find
    gc.disable()
def prime(prior):
    r=fast(KEYS)
    engines=set(r['keys'])
    actors=set(r['actors'])|{x['seed'] for x in read(PLAN)['canon']}
    for phase in prior:
        for x in fast(files(phase))['keys']:
            assert x['key'] not in engines and x['actor'] not in actors
            engines.add(x['key']);actors.add(x['actor'])
    return engines,actors
def tier(u,i,tag):
    return min(ALL[u['region']][i*3:i*3+3],key=lambda e:sig([tag,u['id'],e]))
def unit(u):
    x=u['keys']
    return dict(id=u['id'],seed=u['seed'],tag=u['origin'],role=u['role'],act=u['act'],region=u['region'],
        floor=x['floor'],line=x['line'],owner=x['owner'],history=x['choice'],window=u['window'],
        raw=x['prefix'],public=x['public'],input=x['input'],deck=x['deck'],build=x['build'],digest=sig(u))
def freeze(phase,questions,prior,anchors,info):
    assert not (JOB/'samples'/phase).exists()
    seeds,actors=prime(prior)
    tasks=[];keys=[];bumped=0
    for row in questions:
        s=row['seed'];name=row['id'];e=row['enemy'];n=row['n']
        u=find(name)
        assert sig(u)==row['digest'] and s==u['seed']
        depth=len(u['menus'])
        assert depth in [1,3]
        for inc in range(100):
            tag=f"rp12-v3/{phase}/{name}/{inc}"
            pairs=[]
            for k in range(n):
                q,a=makeq(u,[0]*depth,e,'full',tag,k)
                pairs.append(dict(id=name,enemy=e,k=k,key=str(q['key']),actor=a))
            if any(p['actor'] in actors or p['key'] in seeds for p in pairs):continue
            if len({p['key'] for p in pairs})==len({p['actor'] for p in pairs})==n:break
        else:raise RuntimeError(name)
        bumped+=inc
        for p in pairs:actors.add(p['actor']);seeds.add(p['key'])
        keys.extend(pairs)
        moves=[list(p) for p in seq(depth)]
        for i in range(0,len(moves),4):
            tasks.append(dict(id=name,seed=s,enemy=e,g=phase,n=n,arms='N',moves=moves[i:i+4],tag=tag))
    assert len(tasks)==len(set(map(sig,tasks)))
    print('locked',phase,len(tasks),len(keys),'collisions redrawn',bumped,flush=True)
    return put5(files(phase),dict(phase=phase,questions=questions,tasks=tasks,keys=keys,at=now().isoformat(),
        registry=pin(KEYS),prior=[pin(files(p)) for p in prior],anchors=anchors,policy=sha(POLICY),
        hardware=sha(JOB/'stage8b/backend.json'),bumped=bumped,info=info))
def pilot(phase):
    groups={'PN':['pilot','pilot-breed'],'PO':['restore']}[phase]
    count=320 if phase=='PN' else 224
    rows=[]
    for g in groups:
        sort=sorted((unit(u) for u in candidates(g)),key=lambda v:sig(['pilot-12',phase,v['id']]))
        rows.extend(sort[:count//len(groups)])
    for i,x in enumerate(rows):
        x.update(enemy=tier(x,i%2,'pilot-12'),n=1)
    rows.sort(key=lambda r:(r['tag'],r['seed']))
    freeze(phase,rows,[] if phase=='PN' else ['PN'],[pin(roster(g)) for g in groups],dict(stage='engineering'))
def launch(g,n,limit):
    if done(g).exists():
        assert fast(done(g))['lock']==pin(files(g))
        return
    lock=fast(files(g))
    for ref in lock['anchors']+[lock['registry']]+lock['prior']:open_pin(ref)
    assert lock['policy']==sha(POLICY) and lock['hardware']==sha(JOB/'stage8b/backend.json')
    for r in read(JOB/'stage8b/backend.json')['collector'],read(JOB/'stage8b/backend.json')['proof3']:open_pin(r)
    if g not in ('PN','PO'):
        rule=read(RULE)
        for k,h in rule['scripts'].items():assert sha(HERE/k)==h,k
    if g in ('A','B','TA','TB'):
        f=JOB/'model/predictions.json.gz'
        assert lock['info']['predictions']==pin(f) and fast(f)['locked']<=lock['at']
    tasks=lock['tasks']
    gate(2200000000)
    expected=sum(len(t['moves'])*t['n'] for t in tasks)
    at=time.time()
    underway={};checking={};refs={};verified={};c=Counter()
    j=0;progress=0
    print('begin',g,len(tasks),expected,n,now(),flush=True)
    with ProcessPoolExecutor(n,initializer=initializer) as prod,ProcessPoolExecutor(2,initializer=initializer) as readers:
        while j<len(tasks) or underway or checking:
            while len(underway)<2*n and len(checking)<20 and j<len(tasks) and now()<limit:
                gate(2200000000)
                underway[prod.submit(native.process,tasks[j])]=j
                j+=1
            if not (underway or checking):break
            finished,_=wait([*underway,*checking],timeout=10,return_when=FIRST_COMPLETED)
            for result in finished:
                if result in underway:
                    k=underway.pop(result)
                    refs[k]=result.result()
                    checking[readers.submit(audit.verify_one,refs[k])]=k
                else:
                    k=checking.pop(result)
                    r=verified[k]=result.result()
                    assert r['task']==sig(tasks[k])
                    c.update(r.get('counts',{}))
                    if 'partial' in r:c['unresolved']+=1
                    c['physical']+=refs[k]['bytes']+native.paths(tasks[k])[0].stat().st_size if 'partial' not in r else 0
            if c['battles']>=progress:
                print(g,len(verified),len(underway),len(checking),c['battles'],expected,round(time.time()-at,2),
                      c['unresolved'],shutil.disk_usage(ASSET).free,flush=True)
                progress+=200 if g in ('PN','PO') else 2000
    assert len(refs)==len(verified)==j
    summary=dict(at=at,wall=time.time()-at,scheduled=expected,workers=n,lock=pin(files(g)),time=now().isoformat(),
              total=c,n=j,complete=j==len(tasks),refs=[refs[k] for k in range(j)],audit=[verified[k] for k in range(j)])
    dest=done(g) if summary['complete'] else done(g).with_name(f'{g}-incomplete-{time.time_ns()}.json.gz')
    print('end',g,c,summary['wall'],put5(dest,summary),flush=True)
    if not summary['complete']:raise RuntimeError('cutoff')
    if g in ('PN','PO'):
        initializer()
        x=next(k for k in verified if 'partial' not in verified[k])
        t=time.perf_counter()
        assert verified[x]==audit.verify_one(native.process(tasks[x]))
        print('recovery seconds',time.perf_counter()-t,flush=True)
if __name__=='__main__':
    for g in sys.argv[2:]:
        if g in ('PN','PO') and not files(g).exists():pilot(g)
        deadline=LOCK if g in ('PN','PO') else DATA if g in ('K1','K3','dev') else CUTOFF
        launch(g,int(sys.argv[1]),deadline-timedelta(seconds=60))
