"""Assemble a W40/W160 compatible, CPU-mappable training projection with exact parent IDs."""
from dataset import *
from contextlib import ExitStack
from library import split
def ordered():
    roots=X/'shards'
    keys=['act','legacy','routes','diverse','paired','pairtrials','fresh','third-legacy']
    return keys+sorted(p.name for p in roots.iterdir() if p.name not in keys and p.name.startswith('third-fresh'))
def assemble(label):
    assert label in ('smoke','release','staging')
    gate(4000000000,True)
    receipt=VIEW/(label+'.json')
    assert not receipt.exists()
    run=VIEW/str(time.time_ns());run.mkdir(parents=True)
    start=time.perf_counter();seen=set();enums=defaultdict(dict)
    shardlist=[];sum0=Counter();totals={};byseed={}
    def code(k,v):return enums[k].setdefault(v,len(enums[k]))
    widths={k:run/(k+'.bin') for k in TYPES}
    nf=nc=nt=ni=0
    with ExitStack() as stack:
        out={k:stack.enter_context(f.open('xb')) for k,f in widths.items()}
        def write(k,v):
            out[k].write(np.asarray(v,dtype=TYPES[k]).tobytes())
        write('table',np.zeros(16))
        for name in ordered():
            ct=Counter()
            files=sorted((X/'shards'/name).glob('*/ready.json'))
            if label=='smoke':files=files[:5]
            for path in files:
                if len(shardlist)%50==0:gate(3600000000,True)
                ref=pin(path);s=Shard(ref)
                assert s.r['kind']==name and s.r['encoder']==sha(REPO/'engine/CombatValue/encode.py')
                sh=len(shardlist);shardlist.append(ref)
                ct.update(physical=s.r['counts'].get('physical',0),within=s.r['counts'].get('repeat',0))
                write('table',s.table[1:]);assert np.all(s.table[0]==0)
                assert nt+len(s.table)<2**31
                write('indices',s.values+nt)
                fs=[];cs=[]
                for j,v in enumerate(s.fights):
                    pt=v['partition'];seed=v['seed']
                    if name!='act':assert pt==split(seed)
                    assert byseed.setdefault(seed,pt)==pt
                    trace=bytes.fromhex(v['trace'])
                    if trace in seen:
                        ct.update(across=1,repeat_C=v['C']);continue
                    seen.add(trace);n=v['C'];a=v['first']
                    assert n==len(v['obs']) and (v['win']==(v['Y']>0))
                    ct.update(unique=1,C=n,td=int(v['TD']),zero=int(n==0))
                    fs.append((seed,code('group',room_group(v['room'])),code('source',name),code('enc',v['enc']),
                         v['act'],code('room',v['room']),code('split',pt),code('policy',v['policy']),j,sh,nc,n,
                         v['TD'],v['win'],v['entry'],v['Y'],v['used'],v['mapped'],v['rosters'],
                         bytes.fromhex(v['build']),bytes.fromhex(v['entrance']),trace))
                    for x in range(a,a+n):
                        battle,k,h,y,g,ordinal,rule=s.meta[x]
                        assert battle==j and ordinal==x-a
                        t=int(s.to[x]);next_id=t-a+nc if t>=0 else t
                        assert next_id==(-2 if not v['TD'] else nc+x-a+1 if x<a+n-1 else -1)
                        cs.append((nf,h,y,k,g,next_id,ni+int(s.ptr[x]),s.ptr[x+1]-s.ptr[x],rule,bytes.fromhex(v['obs'][x-a])))
                    nc+=n;nf+=1
                write('fights',fs);write('points',cs)
                nt+=len(s.table)-1;ni+=len(s.values)
            assert ct['unique']+ct['within']+ct['across']==ct['physical']
            totals[name]=ct;sum0.update(ct)
            print(name,len(files),ct,round(time.perf_counter()-start,1),free(),flush=True)
        for f in out.values():f.flush();os.fsync(f.fileno())
    assert nf==sum0['unique']==len(seen) and nc==sum0['C']
    assert all(widths[k].stat().st_size==TYPES[k].itemsize*n for k,n in
               [('indices',ni),('table',(nt+1)*16),('fights',nf),('points',nc)])
    manifest=dict(format='combat.data1.mmap.v1',at=now().isoformat(),enums={k:list(m) for k,m in enums.items()},
         policy=read(POLICY),files={k:pin(p) for k,p in widths.items()},shards=shardlist,battles=nf,C=nc,
         sources=totals,counts=sum0,confirmed=False,cold=pin(JOB/'training/cold.json'),partition=pin(X/'design/partition.json.gz'),
         nonpublic_fields='No seed, world, ID, source, policy, step, label, hidden order or future is forwarded to Value',
         code=sha(HERE/'dataset.py'),actors='All P1 rows start as P0 entries, then use own entire continuation; conditional trials separate')
    return put(receipt,manifest)
if __name__=='__main__':print(assemble(sys.argv[1]))
