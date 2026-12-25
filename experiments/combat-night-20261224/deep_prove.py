"""Independent readback for D2. Reconstruct public bindings and domains and submit the saved
physical tapes to the separate keyed verifier. Do not consult eventual evaluation samples."""
from nchance import *
import deepcert,math
from native22 import fight_job
YARD=T/'deeper'
def setup(d,c,b):
    global shard
    shard=d;faulthandler.enable()
    boot(d,c,b)
    deepnative.primed()
    # A cold verifier has no preceding forward exchange to initialize lane counters.
    for lane in lab.live.nv.LAB.lanes.values():
        lane.clock=Counter();lane.shapes=Counter()
        assert lane.deployment=='reference'and not lane.capture_tensors and not lane.client
    channel=deepcert.verifier()
    assert fh(Path(channel.exe))==KEXE
    put(d/'ready'/str(lab.slot),dict(at=now(),pid=os.getpid(),verifier=KEXE))
def replay(task):
    number,s,receipt,count=task
    x=shard.parent/receipt[1]
    assert fh(x)==receipt[2]
    m=read(x);assert m['ref']==sig(s)and m['n']==count and m['tag']==receipt[0]==number
    b,tape=restore(s['row'])
    assert tape==s['force']and m['depth']==2
    at=len(tape)
    pub=sig(['night/D2/public/v1',s['row']['cell'],b['enc'],tape,s['pub']])
    assert pub==m['identity']
    assert m['kid']==(1<<32)+int(sig(['night/D2/quotes/v1',pub])[:15],16)
    for label,k in m['points'].items():
        p=s['paths'][label]['path']
        assert m['options'][k][0]==p
    if s['paths']['draw']['witness']['kind']=='C':
        assert m['options'][m['points']['draw']][1]==m['base']['P']['extra']is not None
    assert len(m['rows'])==receipt[3]==len(m['options'])*count
    name=(lab.live.W if b['act']==2 else 'B40')if b['room']in('Elite','Boss')else'JB'
    assert m['engine']==name
    state=defaultdict(dict);checked=set();arms=Counter();tasks=[];goals=[];charges=Counter();visited=set();peak=0
    for arm,v in m['base'].items():charges[arm]+=v['paid']
    def ask(prefix,tail,key,point,stamp=None):
        assert tail
        job=fight_job(b['seed'],b['prefix']+tape+prefix,b)
        job.update(act=b['act'],search=False,paired_audit=tail,chance_first_c=point is not None)
        if prefix:job.update(tx_at=at+len(b['prefix']),tx_key=key)
        else:job.update(paired_sample=key)
        tasks.append(job);goals.append((tail,point,stamp))
    for row in m['rows']:
        j=row['j'];h=row['h'];charges['continuation']+=row['paid']
        assert 0<=j<len(m['options'])and 0<=h<count and(j,h)not in checked
        checked.add((j,h))
        key=int(sig(['night/D2/planning/v1',pub,h])[:15],16)
        assert row['key']==key
        visited.add(key)
        if not row.get('score'):
            assert row['status']in('ConditionalPublicMismatch','DeepLimit','Truncated')
            arms['unresolved']+=1;continue
        seq,end=m['options'][j]
        path=row['tape'];assert path[:len(seq)]==seq
        leaf=row['leaves']
        assert len(leaf)==min(2,len(row['cs']))
        if end is not None:assert leaf and sig(leaf[0])==end
        left=0;vs=[]
        for (last,check),board in zip(row['cs'][:2],leaf,strict=True):
            assert sig(board)==check and board['phase']=='PlayerTurnStart'
            stop=last-at+1
            if stop==left:
                assert left and prev==check
                arms['collapsed']+=1
            else:
                assert left<stop<=len(path)
                ask(path[:left],path[left:stop],key,check)
            left=stop;prev=check
            _,y=lab.live.nv.LAB.lanes[name].score(dict(c_menu=[dict(end=board)],deck=row['deck']))
            vs.append(float(y[0]));arms['scored']+=1
        if 'hp'in row:
            vs.extend([row['hp']]*(2-len(vs)))
            ask([],path,key,None,row)
        for v,u in zip(vs,row['score'],strict=True):
            assert math.isclose(v,u,abs_tol=.00005,rel_tol=1e-6),(v,u)
            peak=max(peak,abs(v-u))
        for stamp,action in row['info']:
            # Include the already chosen public path, with all observations up to this action.
            assert state[j].setdefault(stamp,action)==action
            arms['later_decisions']+=1
        arms['complete']+=1
    assert charges==Counter(receipt[5])and arms['complete']==receipt[4]
    operator=deepcert.verifier()
    for start in range(0,len(tasks),24):
        result=operator.check(tasks[start:start+24])
        for a,(path,mark,row)in zip(result,goals[start:start+24],strict=True):
            assert len(a['actions'])==len(path)
            arms['actions']+=len(path)
            if mark is None:
                assert a['status']=='verified'and all(a[k]==row[k]for k in ('hp','after','win'))
                arms['terminal']+=1
            else:
                assert a['status']=='verified_first_c'and a['step']==len(path)-1 and mark==sig(a['board'])
                arms['c']+=1
    arms['states']=sum(len(v)for v in state.values())
    return [number,dict(arms),peak,sorted(visited)]
def run(tag):
    source=YARD/tag;cfg=read(source/'config.json');declaration=YARD/(tag+'-roster.json')
    roster=read(declaration)
    assert fh(declaration)==cfg['definitions']and fh(H/'deeper.py')==cfg['code']['deeper.py']
    done=read(source/'done.gz');assert done['config']==fh(source/'config.json')
    pack=CH/'frozen'/f'plans_{tag}.gz'
    assert fh(pack)==roster['roster']
    f=source/'replay'
    assert not (f/'readback.gz').exists()
    runpath=source/('readback'+str(time.time_ns()))if f.exists()else f
    prepare(runpath,'n12','independent D2 verifier and C head reload')
    tasks=[(i,x,y,roster['k'])for i,(x,y)in enumerate(zip(read(pack),done['files'],strict=True))]
    results,bill=parallel(runpath,5,0,setup,replay,tasks,750)
    c=Counter();keys=set();peak=0
    for i,q,v,vs in results:
        c.update(q);assert not keys.intersection(vs)
        keys.update(vs);peak=max(peak,v)
    assert len(keys)==roster['k']*roster['eligible']
    out=put(f/'readback.gz',dict(done=fh(source/'done.gz'),proof=KEXE,code=fh(Path(__file__)),at=now(),
        bill=bill,worker_log=runpath.name,counts=c,max_c_diff=peak,items=sorted(results)))
    print(tag,c,peak,bill,out)
