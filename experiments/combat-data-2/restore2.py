"""Controlled failure and restart. The real release and source directories are never mutated."""
from contract2 import *
from library2 import Dataset,index,encoded
import subprocess

def interruption():
    import produce2
    from sources2 import Inputs
    guard(64*10**6)
    fixture=W/'fixtures'/str(time.time_ns())
    folder=fixture/'stage/aborted'
    cmd='from contract2 import *;p=Path(sys.argv[1]);put(p/"data.bin",b"interrupted");os._exit(17)'
    s=subprocess.run([sys.executable,'-B','-c',cmd,str(folder)],cwd=E)
    assert s.returncode==17 and not list((fixture/'shards').glob('*'))
    plan=read(W/'plan.json')['plan'];negative={}
    def refuse(key,path):
        try:index(path,plan)
        except (AssertionError,ValueError,KeyError,FileNotFoundError)as e:negative[key]=type(e).__name__
        else:raise RuntimeError('accepted '+key)
    refuse('abort',folder)
    src=Inputs()
    jobs,after=produce2.pending(src,0,1,set())
    assert jobs==[(0,0)] and after==1
    old=Dataset(only=[W/'shards/spilot8_00000'],verify=True)
    key=sig([plan,src[0]['occurrence']]);record=encoded(old.battle(key))
    p=fixture/'stage/retry'
    produce2.rawfile(p,[record],plan)
    audit=produce2.independently(p)
    assert audit['counts']['battles']==1 and audit['counts']['C']==len(record['cuts'])
    publish(p/'receipt.gz',dict(assigned=jobs,results=audit))
    publish(p/'seal.json',dict(closed=digest(p/'closed.json'),receipt=digest(p/'receipt.gz')))
    final=target(fixture/'shards/sretry')
    assert not list(final.parent.glob('*'))
    p.rename(final)
    assert len(list(final.parent.glob('*')))==1
    entries={item[0][1]for item in index(final,plan)}
    rest,end=produce2.pending(src,0,1,entries)
    assert rest==[(1,0)] and end==2 and entries=={record['entry']}
    for name in ['seal.json','receipt.gz','index.gz','data.bin']:
        sample=fixture/('bad-'+name)
        for part in final.iterdir():
            b=part.read_bytes()
            if part.name==name:
                b=raw(dict(read(part),receipt='bad'))if name=='seal.json'else b[:-1]+bytes([b[-1]^17])
            put(sample/part.name,b)
        refuse(name,sample)
    evidence=dict(fixture=fixture.name,negative=negative,aborted=s.returncode,retry=jobs,repeat=rest,receipt=audit,keys=sorted(entries))
    publish(fixture/'resume.json',evidence)
    print('resume',fixture.name,negative)
def run(mode='restart',*args):
    if mode=='restart':interruption()
    elif mode=='replay':replay(*args)
    else:raise ValueError(mode)


def parent(v,first=None):
    """Cold reconstruction from authoritative parent, without using the packed input cache."""
    import sources2
    a=v['parent'];i=a['shard'];ref=sources2.catalog()[i]
    assert ref['sha256']==a['master']
    batch=load(ref)
    if batch['kind']in ('legacy','paired'):
        import history2 as hs
        slot=load(batch['index'])['parents'][a['receipt']]
        key=int(Path(slot['path']).name.split('.')[0])if batch['kind']=='paired'else slot[0]
        role='paired'if batch['kind']=='paired'else slot[1]
        assert sig([key,a['start']])==v['entry']
        with closing(hs.Pipe(hs.BIN))as pipe:
            pair,=hs.batch(i,{key:(v['ancestor'],role)},pipe)
        t,=[u for u in pair[1]if u['id']==a['id']]
        assert a=={k:t[k]for k in a}
        return t
    key=load(batch['extra']['bundle'])[a['receipt']]['seed']
    assert sig([key,a['start']])==v['entry']
    if v['source']in ('fresh','fresh-ordinary'):
        desc=dict(seed=key,donor=v['ancestor'],ordinal=a['ordinal'],shard=i,id=a['id'],cell=v['cell'],src=v['source'])
        t=sources2.source(desc,*sources2.parent(i))
    else:
        assert v['source']=='fresh-A1'
        import extra2
        assert digest(extra2.BIN)==read(extra2.OUT/'lock.json')['sha']
        with closing(extra2.Pipe(extra2.BIN))as pipe:
            pair,=extra2.projected(i,{key:v['ancestor']},pipe)
        t=pair[1][a['ordinal']]
    assert a=={k:t[k]for k in a}
    return t

def cold_battle(v,t):
    """Full actual replay, using only parent prefix and the selected actions, without the online controller."""
    import verify2 as pr
    b=pr.board(t);q=pr.src.h.pv.hdr(b)
    frame,=pr.ver.probe(**q,init=True)
    assert pr.admit(t,frame)==b
    tape=[x[0]for x in v['actions']]
    u=dict(tape=tape,won=v['result']=='win',settled=v['hp_T'])
    pr.ver.independent(dict(prefix=b,frame=frame),u)
    frames=pr.ver.probe(**q,init=True,actions=tape)
    a=pr.obs(**q,tape=tape,solve=False)
    z4=pr.trace(**q,tape=tape,depth=0,trace=True)
    proof=dict(native=u,frames=frames)
    bound=u['proof']['binding']
    assert bound['status']=='verified' and bound['win']==u['won'] and bound['hp']==u['settled']
    assert [y for x,y,z in v['actions']]==bound['actions']
    w=dict(settled=[dict(hp=u['settled'],cs=bound['cs'],after=bound['after'])],status=v['status'])
    z=dict(result=dict(world=w),meta=dict(picks=v['witnesses']['forecast']))
    rebuilt=pr.compact(t,z,proof,a,z4,v['witnesses']['checks'],v['plan'],0)
    # Online decisions are deliberately absent. Only their immutable digest is carried.
    rebuilt['witnesses']['issued']=v['witnesses']['issued']
    if 'binary64'in v['witnesses']:
        rebuilt['witnesses']['binary64']=v['witnesses']['binary64']
    del rebuilt['proof']
    assert sig(rebuilt)==v['proof'],[k for k in rebuilt if rebuilt[k]!=v[k]]
    return v['proof']

def selections(db):
    rows=sorted(db.batches)
    picks={rows[k] for k in (0,len(rows)//2,-1)}
    per=defaultdict(list)
    for k,(p,q) in db.bykey.items():per[tuple(q[0][3:5])].append(k)
    out={index(p,db.plan)[0][0][0] for p in picks}
    for a in per.values():out.update(a[i]for i in (0,len(a)//2,-1))
    return sorted(out)
def replay(*keys):
    import verify2 as pr
    guard(80_000_000,480)
    db=Dataset()
    # Import the historical verifier only after the source adapters have exited.
    tasks=keys or selections(db)
    raw_input=subprocess.check_output([sys.executable,'-B',str(E/'restore2.py'),'intake',*tasks],cwd=E)
    roots=orjson.loads(raw_input)
    pr.setup()
    out={}
    for k in tasks:
        v=db.battle(k)
        out[k]=cold_battle(v,roots[k])
    publish(W/'replay'/f'{time.time_ns()}.json',dict(count=len(db.bykey),sample=out,stamp=stamp()))
    print('cold parent FULL',len(out),len(db.bykey),stamp())


if __name__=='__main__':
    assert sys.argv[1]=='intake'
    db=Dataset()
    sys.stdout.buffer.write(raw({k:parent(db.battle(k))for k in sys.argv[2:]}))
