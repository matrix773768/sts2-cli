"""Native O96 and P-A/K2, immutable per-version lanes. No sampler or criterion here."""
from session import *
from rp_collect import nv,engines,runtime,Trace,Finalize,ProcessPoolExecutor
import paired
from monitoring import own_account
def cpu():
    lab=nv.LAB;seen=set();t=time.process_time_ns()
    for w in (lab.bridge,lab.proof,lab.boundary_proof,lab.act_proof,lab.outer_proof,paired.TRACE.p):
        p=getattr(w,'proc',w)
        if p is None or p.pid in seen:continue
        t+=own_account(p._handle)[0];seen.add(p.pid)
    return t
def allocate(src,refs,per):
    names=['P0',*refs];out=[]
    for g in TIERS:
        parents=[]
        for s,ref,allrows,ok in src['parents']:
            entries=[z for z in allrows if z[1]==g]
            if not entries:continue
            assert ok
            j,_,start,enc=min(entries,key=lambda z:(sig(['CT1-root-v1',g,s,z[2]]),z[2],z[0]))
            order=sorted(names,key=lambda n:(sig(['CT1-order-v1',s,g,start,n]),n))
            parents.append(dict(seed=s,parent=ref,j=j,start=start,room=g,enc=enc,order=order))
        out.extend(sorted(parents,key=lambda p:(sig(['CT1-root-v1',g,p['seed']]),p['seed']))[:per])
    return sorted(out,key=lambda p:(sig(['CT1-run-v1',p['seed'],p['room']]),p['seed'],p['room']))
def tensor_id(m):
    h=hashlib.sha256()
    for k,v in m.state_dict().items():
        h.update(k.encode());h.update(v.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()
class Lab(paired.Versioned):
    def __init__(self,refs):
        nv.AdaptLab.__init__(self,runtime(),*engines(),None)
        self.version='P0';self.calls=Counter()
        self.ids={'P0':tensor_id(self.lanes['B40'].sc.model)}
        for name,ref in refs.items():
            x=nv.p.torch.load(open_pin(ref),map_location='cpu',weights_only=True)
            lane=nv.Lane('O96','compact')
            m=lane.sc.model
            assert lane.reference_forward.__self__ is m
            # Lane.measured closes over this precise instance, keep its identity.
            for k,v in type(m)(int(x['width'][1:])).named_children():setattr(m,k,v)
            m.load_state_dict(x['weights'],strict=True);m.eval()
            self.ids[name]=tensor_id(m)
            if 'hash' in x:assert self.ids[name]==x['hash']
            if 'name' in x:assert x['name']==name
            lane.score=nv.checked_scorer(lane.score)
            self.lanes[name]=lane
def setup(refs):
    nv.p.torch.set_num_threads(1)
    paired.ARMS=('P0',*refs)
    nv.LAB=Lab(refs)
    Finalize(None,nv.LAB.close,exitpriority=25)
    paired.TRACE=Trace();Finalize(None,paired.TRACE.close,exitpriority=30)
def load_entry(item):
    entry=obj(open_pin(item['parent']))['record']['entries'][item['j']]
    assert entry['seed']==item['seed'] and entry['room']==item['room'] and entry['start']==item['start']
    return entry
def battle(entry,n):
    tick=time.perf_counter();start=cpu()
    a,f=paired.isolated(entry,n)
    a.update(cpu_ns=cpu()-start,wall=time.perf_counter()-tick,tensor=nv.LAB.ids[n])
    assert all(k.startswith(('B40' if n=='P0' else n)+'/2/'+entry['room']+'/') for k in a['lanes'])
    assert a['summary']['Y']==(f['hp'] if f['win'] else 0)
    return a
def equivalent(a,b):
    assert a['tensor']==b['tensor']
    assert a['world']['settled']==b['world']['settled']
    assert nv.without_times(a['world']['search_log'])==nv.without_times(b['world']['search_log'])
    assert nv.without_times(a['info']['b_receipts'])==nv.without_times(b['info']['b_receipts'])
    assert a['resource_proof']['end']==b['resource_proof']['end']
def unique(item):return str(item['seed'])+'-'+item['room']
def suite(args):
    dest,item=args
    guard(4800000000)
    path=dest/'battles'/(unique(item)+'.json.gz')
    if path.exists():
        old=obj(path);assert old['item']==item and len(old['answers'])==len(item['order'])
        return pin(path)
    entry=load_entry(item);ans={}
    try:
        for name in item['order']:
            ans[name]=battle(entry,name)
        base=ans['P0']['world']['audit_root_public']
        assert all(a['world']['audit_root_public']==base for a in ans.values())
        return put(path,dict(item=item,answers=ans))
    except Exception:
        put(dest/'exceptions'/f'{time.time_ns()}.json.gz',dict(item=item,partial=ans,failed=name,reason=traceback.format_exc()))
        raise
def run(dest,items,refs,workers):
    start=time.perf_counter();out=[];times={}
    with ProcessPoolExecutor(workers,initializer=setup,initargs=(refs,)) as pool:
        for i,ref in enumerate(pool.map(suite,[(dest,p) for p in items]),1):
            out.append(ref)
            if i in (1,workers,len(items)) or i%16==0:
                times[i]=time.perf_counter()-start
                print(i,len(items),round(times[i],2),free(),flush=True)
    return dict(raw=out,seconds=time.perf_counter()-start,splits=times,workers=workers)
