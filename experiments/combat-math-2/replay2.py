"""Cold tape reader. Uses corrected original transitions only. No optimization oracle."""
from cm2 import *
from machine2 import Unit
from audit5 import commitment
from trial import plain
def physical(p,inp,x):
    row=x['row'];tape=row['tape'];seq=p(**inp,actions=tape)
    assert len(seq)==len(tape)+1 and 'board'not in seq[-1]
    assert [v['index']for v in seq[1:]]==tape and len(tape)<=180
    hp=seq[-1]['settled'];loss=sum(max(0,a-b)for y in seq[1:]for a,b in y['paid'])
    board=sha(raw(seq[0]['board']))
    assert board==x['init'] and hp==x['settled'] and loss==x['loss'] and int(hp==0)==x['dead']
    assert [v['paid']for v in seq[1:]]==x['paid'] and len(tape)==x['steps']
    pots=sum('DrinkPotion'in f['detail'][i]for f,i in zip(seq,tape))
    return seq,dict(loss=loss,dead=int(not hp),steps=len(tape),potions=pots,init=board,tape=sha(raw(tape)),cpu=x['cpu'],wall=x['wall'])
def basic(p,inp,x,m,schedule):
    arm=x['arm'];seq,data=physical(p,inp,x)
    if arm=='P':
        v=x['original']
        assert x['cpu']==x['end'][1]-x['start'][1]-x['env'] and x['wall']==x['end'][0]-x['start'][0]
        assert v['por']['cap']==192 and not v['por']['counts'][0]and v['tape']==x['row']['tape']
        assert v['audit_root_public']['board']==seq[0]['board']and v['settled'][0]['hp']==seq[-1]['settled']
    else:
        delta=[u-v for u,v in zip(x['after'],x['before'],strict=True)]
        assert min(delta)>=0 and sum(delta[1:4])==x['cpu'] and delta[0]==x['wall'] and delta[4]==x['physical']
        if arm=='g6':
            # Physical input uses explicit deck additions, the replay code needs the fixed R controller ID.
            n=inp['seed']+32*4;ctr=Counter()
            _,loss,h=replay(n,[plain(v)for v in seq],ctr)
            assert loss==x['loss']
            commitment(4,h,x['row']['log'])
            assert not x['row']['log']['fallback']
        else:
            check.history(seq[0],inp);g=Game(seq[0]);s=g.init;g.maxhp=seq[0]['board']['max_hp']
            assert g.code==x['row']['key']
            costs=Counter();used=set();resolved=[]
            for state,f,nf in zip(x['row']['states'],seq[:-1],seq[1:],strict=True):
                assert tuple(map(int,state['state']))==s and sha(raw(f))==state['public']
                acts=check.compare(g,s,m,f);a=state['action']
                assert sorted(acts)==state['menu']and acts[a]==nf['index']==state['idx']and g.label(a)==state['label']
                quotes=state['quote'];assert bool(quotes)==(len(acts)>1)
                if quotes:
                    requests=[]
                    if arm=='plus':
                        for idx,(low,high,e,r,b)in enumerate(schedule):
                            if idx not in used and low<=sum(s[3:6])+s[60]<=high and s[21]<=e:
                                used.add(idx);requests.append((3,b if g.count[10]else r));break
                    requests.extend([(2,120000),(1,300000),(1,1800000)])
                    assert [(q['t'],q['limit'])for q in quotes]==requests[:len(quotes)]
                    costs['decisions']+=1
                    costs['requested'+str(quotes[0]['t'])]+=1
                    costs['depth'+str(quotes[-1]['t'])]+=1
                    for j,q in enumerate(quotes):
                        t=q['t'];ans=q['answer']
                        costs['calls']+=1;costs['width_retry']+=int(ans.get('retry_width',False))
                        if 'account'in q:
                            costs['batched']+=q['account'][6];costs['skipped']+=q['account'][7];costs['regular']+=q['account'][8];costs['direct']+=q['account'][9]
                        if j+1==len(quotes):
                            assert ans['act']==a and ans['lo']==ans['up'] and ans['nodes']<=q['limit']
                            costs['nodes_ok']+=ans['nodes'];resolved.append([t,a,ans['lo']])
                        else:
                            assert 'act'not in ans and 'stop'in ans
                            costs['stops']+=1;costs['stop'+str(t)]+=1
                            costs['aborted_ns']+=q['wall']
                    costs['mean_numerator']+=quotes[-1]['t']
                y,paid,w,d=check.audit_edge(g,s,a,m,f['board']['hp'],nf)
                assert nf['paid']==state['paid']and (paid,w,d)==(state['price'],state['weight'],state['den'])
                assert paid==sum(max(0,a-b)for a,b in nf['paid'])and 0<w<=d
                s=y
            assert s is None and sha(raw(seq[-1]))==x['row']['terminal']
            data.update(artifacts=costs,decisions=sha(raw(resolved)))
    assert sha(raw(seq))==x['fingerprint']
    return data
def ref_panel(p,inp,q):
    seq=p(**inp,actions=q['full']['world']['tape']);world=q['full']['world']
    assert q['full']['verification']=='FULL'and q['full']['verified']
    assert sha(raw(seq))==q['trace']and sha(raw(seq[0]['board']))==q['board'] and seq[0]['board']==world['audit_root_public']['board']
    assert not world['por']['counts'][0]and world['por']['cap']==192
    assert [v['index']for v in seq[1:]]==world['tape'] and 'board'not in seq[-1]
    loss=sum(max(0,a-b)for v in seq[1:]for a,b in v['paid'])
    assert loss==q['loss']and q['dead']==(seq[-1]['settled']==0)
    assert q['end'][1]-q['start'][1]-q['env']==q['cpu']and q['end'][0]-q['start'][0]==q['wall']
    return dict(loss=loss,dead=q['dead'],steps=len(seq)-1,init=q['board'],tape=sha(raw(world['tape'])),cpu=q['cpu'],wall=q['wall'],
        potions=sum('DrinkPotion'in f['detail'][i]for f,i in zip(seq,world['tape'])))
def records(file):
    # Read one P trace at a time. Delimiters here belong to the pinned
    # sorted-key writer. Fail if shape/count differs or any fragment is invalid.
    import orjson
    start=b'{"logs":['
    delim=b'},{"arm":"P",'
    count=0
    with gzip.open(file,'rb') as fp:
        assert fp.read(len(start))==start
        buf=b''
        while block:=fp.read(2**21):
            buf+=block
            while (at:=buf.find(delim))>=0:
                yield orjson.loads(buf[:at+1])
                count+=1;buf=buf[at+2:]
            assert len(buf)<80e6 and safe()>73e9 and meter()[1]<2e9
        end=orjson.loads(start+buf)
        assert count==119 and len(end['logs'])==1
        yield end['logs'][0]
def war(j,n):
    f=unlock();base=Z2/'war/main';sched=f['cpu_calibration_and_depth_schedule'];plan=read(Z2/'battle.json')
    assert hashfile(Z2/'battle.json')==f['battle_plan_sha256']
    files=read(base/'done.json')['files'];pfiles=read(Z2/'phys/main/done.json')['files']
    by={}
    for key,h in pfiles.items():
        if key.endswith('.gz'):
            assert hashfile(Z2/key)==h
            for rec in records(Z2/key):
                idx=rec['s'],rec['cell'];assert idx not in by
                v=rec['original'];assert all(row['stats']['steps']<=192 for row in v['search_log'])
                rec['original']={k:v[k] for k in ('por','tape','settled')}
                rec['original']['audit_root_public']={'board':v['audit_root_public']['board']}
                by[idx]=rec
    assert len(by)==960
    p=Probe('g3');m=Unit('w');out=[]
    try:
        for idx in range(j,len(plan),n):
            path=base/f'{idx:04}.gz'
            assert hashfile(path)==files[str(path.relative_to(Z2))]
            shard=read(path);pt=plan[idx];assert shard['pt']==pt
            s=pt['master'];i=pt['enc']
            for cell,y in zip((1,3),shard['items'],strict=True):
                inp=req(s,i,cell);assert inp==y['inp']
                runs=y['runs'];assert set(runs)==({'w','c','plus','g6'}if cell==1 else {'w','c','plus'})
                runs['P']=by.pop((s,cell));assert runs['P']['i']==i
                result=dict(master=s,enc=i,cell=cell,ok={},fail={})
                for arm,r in runs.items():
                    assert arm==r['arm']
                    if 'error'in r:result['fail'][arm]=r['error'];continue
                    result['ok'][arm]=basic(p,inp,r,m,sched)
                assert len({v['init']for v in result['ok'].values()})==1;out.append(result)
    finally:m.close();p.close()
    print('cold',j,len(out),meter()[1],safe(),flush=True)
    save(f'check-war/{j}.gz',out)
def other(part):
    f=unlock();m=Unit('w')
    if part=='cross':
        p=Probe('g3');source=verified('cross')
        lines=[r for file in source['files']for r in read(Z2/file)]
        assert sorted(x['idx']for x in lines)==list(range(128))
    else:
        guard=guarded(part);p=Bound(guard)
        lines=[r for file in verified('transfer')['files']if Path(file).name.startswith(part+'-') for r in read(Z2/file)]
        keys=[x['meta']for x in lines]
        assert sorted(keys,key=lambda x:x['entry'])==sorted((r for r in read(Z2/'selected.gz')if r['part']==part),key=lambda x:x['entry'])
        data=inputs(part,[x['rank']for x in keys if x['new']['admit']])
        ps=[r for file in verified('reference')['files']if Path(file).parent.name.startswith(part+'-') for r in read(Z2/file)]
        lookup={z['entry']:z for z in ps}
        assert len(lookup)==len(ps)==len(data)
    out=[]
    try:
        for x in lines:
            if part=='cross':
                y=dict(group=x['group'],master=x['s'],enc=x['i'],admit=x['eligibility']['admit'],ok={},fail={})
                inp=x['inp']
                assert inp==case(domain('transfer')[x['idx']],ORDER[x['idx']%4],f['cross'][x['idx']//32])
                if 'conflict'in x:y['fail']['fan']=x['conflict']
                if 'fan'in x:y['fan']=len(x['fan']['fan'])
            else:
                r=x['meta'];y=dict(entry=r['entry'],master=r['world_key'],room=r['room'],enc=r['enc'],part=part,admit=r['new']['admit'],old=r['old']['admit'],ok={},fail={})
                if y['admit']:
                    v=data[r['rank']];guard(v['r']);p.bind(v);inp=v['request']
                    z=lookup[r['entry']];assert z['world_key']==r['world_key']==v['r']['world_key']
                    y['ok']['P']=ref_panel(p,inp,z)
            out.append(y)
            assert not x['runs']if not y['admit']else set(x['runs'])==({'w','c'}if part=='cross'else {'w','c','plus'})
            for arm,r in x['runs'].items():
                if 'error'in r:y['fail'][arm]=r['error'];continue
                y['ok'][arm]=basic(p,inp,r,m,f['cpu_calibration_and_depth_schedule'])
            assert len({v['init']for v in y['ok'].values()})<=1
    finally:m.close();p.close()
    print(part,len(out),sum(y['admit']for y in out),Counter(k for y in out for k in y['fail']),flush=True)
    save(f'check-extra/{part}.gz',out)
def run(cmd,n):
    if cmd=='war':
        verified('war/main');verified('phys/main')
        jobs=[('warjob',j,n) for j in range(n)];folder='check-war';names=[str(j)for j in range(n)]
    else:
        names=['build','probe','cross'];jobs=[('side',k)for k in names];folder='check-extra'
    sec=multi('replay2.py',jobs)
    manifest(folder,[Z2/f'{folder}/{x}.gz'for x in names],elapsed=sec)
    print(cmd,sec,now(),flush=True)
if __name__=='__main__':
    cmd,*a=sys.argv[1:]
    if cmd=='warjob':war(*map(int,a))
    elif cmd=='side':other(a[0])
    else:run(cmd,int(a[0]))
