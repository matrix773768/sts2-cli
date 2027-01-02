"""Optional DATA-1 supplementary P0/train donors. No old results or counters in Plan."""
from sources2 import *
from pedigree2 import PART,PANEL,TREE,PINS
def universe():
    """Only identity/protection indices here. No panel rows from other partitions."""
    for p,h in PINS.items():assert digest(p)==h
    os.chdir(R)
    sys.path.insert(0,str(E.with_name('combat-a1-eb-panel-1')))
    import identity1 as ids
    p=read(PANEL)
    deny,_=ids.audit_deny(p,L/'combat-night-20261224/run01/roles.gz')
    for z in p['plan']:deny.update(ids.four(z))
    tree=read(TREE)
    assert len(deny)==tree['oldAliases']
    for seq in tree['worlds'].values():
        for z in seq:deny.update(ids.four(z))
    u=read(PART);roles=u['roles']
    assert digest(P/'design/os1.json')=='3970527a90afef74fe744bd94d67760735cc224975cf38d9c17c74fb879b9a03'
    base=read(P/'design/os1.json');assert checked(base['split'])==PART
    inv=load(base['inventory'])['panels']
    select={}
    for name in ('main-raw','end-raw'):
        first,n=inv[name]['assigned']
        for s in range(first,first+n):select[s]=name
    assert set(select)<=set(roles['OS1'])
    for s in roles['paired']:select[s]='paired'
    assert len(select)==17408
    for lo,n in u['legacy'].values():
        for s in range(lo,lo+n):deny.update(ids.four(ids.remap(s)))
    for s in u['act']:deny.update(ids.four(ids.remap(s)))
    for z in u['canon']:
        if z['seed']not in select:deny.update(ids.four(z))
    for s in roles['OS1']:
        if s not in select:deny.update(ids.four(ids.remap(s)))
    sys.path.insert(0,str(E.with_name('combat-td-1')))
    from library import split
    rows={s:ids.remap(s)for s in select}
    hits=Counter(k for r in rows.values()for k in ids.four(r))
    pool={};reasons=Counter()
    for seed,kind in sorted(select.items()):
        z=rows[seed];ks=ids.four(z)
        if split(seed)!='train':why='nontrain'
        elif len(ks)!=4 or ks&deny or any(hits[k]>1 for k in ks):why='protected'
        else:
            why='candidate'
            pool[seed]=(sha(z['master'].encode()),kind)
        reasons[kind+'/'+why]+=1
    return pool,dict(excluded=len(deny),blocked=sig(sorted(deny)),buckets=reasons,cohort=sig(pool))


from extra2 import BIN,OUT,Pipe
from concurrent.futures import ThreadPoolExecutor
import threading
OS=L/'outer-search-1/night01'
def refs():
    return [i for i,ref in enumerate(catalog())if any('/'+n+'/'in ref['path']for n in ('legacy','paired'))]
def unwrap(kind,slot,s,role):
    if kind=='paired':
        assert role=='paired' and A/slot['path']==P/'paired/worlds'/f'{s}.json.gz'
        q=load(slot)
        if 'problem'in q:return None
        d=q['data'];assert d['seed']==s
        assert d['verification']=='FULL' and d['proof']['actual'] and d['proof']['outside']
        assert d['result']['arm']=='B2-NBC'and not d['result']['invalid'] and not d['scoring']['adapted']
        v=d['world'];assert v['world']==s
        assert v['tape']==d['result']['tape']
        return dict(seed=s,tape=v['tape'],verification='FULL')
    assert kind=='legacy' and role==slot[1] and s==slot[0]
    p=OS/'panels'/role
    assert role in ('main-raw','end-raw')
    result=p/f'{s}.receipt.json'
    assert digest(result)==slot[2]
    rec=read(result);assert rec['seed']==s and rec['file']['sha256']==slot[3]
    assert A/rec['file']['path']==p/f'{s}.json.gz'
    if not rec['full']or not rec['effective']:return None
    r=load(rec['file']);v,=r['worlds']
    assert r['seed']==v['seed']==s and r['spec']==rec['spec'] and v['resolved']and v['full']
    assert rec['digest']==v['verified']['digest'] and v['status']==slot[4]==rec['status']
    assert sig(v['tape'])==slot[5]
    return dict(seed=s,tape=v['tape'],verification='FULL')
def batch(i,allowed,pipe):
    ref=catalog()[i];f=load(ref);kind=f['kind']
    assert kind in ('legacy','paired')
    if kind=='legacy':assert f['extra']['origin']['sha256']==digest(P/'design/os1.json')
    idx=load(f['index']);ix=idx['fights'];pub=None
    names=defaultdict(list)
    for o,row in enumerate(ix):
        if row['seed']not in allowed:continue
        assert row['partition']=='train'and row['policy']=='P0'and row['act']==2
        if row['room']in ('Elite','Boss'):names[row['receipt']].append(o)
    out=[]
    for j,slot in enumerate(idx['parents']):
        s=int(Path(slot['path']).name.split('.')[0])if kind=='paired'else slot[0]
        if s not in allowed:continue
        donor,role=allowed[s]
        tape=unwrap(kind,slot,s,role)
        if tape is None:
            assert j not in names;out.append((s,None));continue
        items=[]
        if j in names and pub is None:pub=load(f['public'])
        for o in names[j]:
            meta=ix[o]
            assert o<10000
            x=dict(seed=s,donor=donor,ordinal=o,shard=i,id=200000000+i*10000+o,cell='2'+meta['room'],src=kind+'-A2')
            items.append(source(x,ix,pub,{j:tape},ref))
        z=pipe(seed=s,tape=tape['tape'])
        assert z['seed']==s
        for o,v in enumerate(z['roots']):
            raw_board=v.pop('board');menu=v.pop('menu')
            assert v['public']['act']==1 and v['public']['ascension']==10
            assert v['entry']==raw_board['hp'] and v['floor']==v['public']['floor']
            assert v['room']in('Elite','Boss') and menu
            at=v['start'];assert 0<at<len(tape['tape']) and j<100 and o<100
            items.append(dict(v,src=kind+'-A1',seed=s,donor=donor,ordinal=o,shard=i,
              id=300000000+i*10000+j*100+o,cell='1'+v['room'],receipt=j,master=ref['sha256'],
              prefix=tape['tape'][:at],occurrence=sig([s,at]),opening=sig([v['public'],raw_board,v['before']]),
              menu=sig(menu)))
        out.append((s,items))
    return out

def prepare(small=False):
    guard(520_000_000)
    assert digest(BIN)==read(OUT/'lock.json')['sha']
    started=elapsed();allowed,proof=universe()
    fresh=read(W/'extend.json')
    assert len(set(q[0] for q in allowed.values()))==len(allowed)
    print(proof['buckets'],stamp(),flush=True)
    if small:
        with closing(Pipe(BIN))as child:
            for i in (256,1092):
                x=batch(i,allowed,child)
                print(i,len(x),Counter(t['cell']for k,ts in x if ts for t in ts),flush=True)
        return
    freeze(W/'history-contract.json',dict(eligibility=proof,prior=sig(fresh),plan=read(W/'plan.json')['plan'],
       eligible='Only reassigned DATA-1 historical training worlds in P0 legacy main-raw, end-raw and P0 paired. No dev or alternative policy. All aliases excluded from evaluations perpetually.',
       order='First room for each donor then depth ranks. Deterministic independent treatment of each source and room. No outcome, no tactical filters.'))
    live=[];lock=threading.Lock();pr=threading.local()
    def worker(i):
        if not hasattr(pr,'pipe'):
            pr.pipe=Pipe(BIN)
            with lock:live.append(pr.pipe)
        return batch(i,allowed,pr.pipe)
    data={};keys=set();seen=set();failed=[];level=defaultdict(lambda:defaultdict(list));counts=Counter()
    try:
        with ThreadPoolExecutor(5)as ex:
            for j,group in enumerate(ex.map(worker,refs())):
                if j%50==0:
                    print(j,len(seen),len(data),round(elapsed()-started,1),flush=True);guard(450_000_000)
                for seed,rows in group:
                    assert seed not in seen
                    seen.add(seed)
                    if rows is None:failed.append(seed);continue
                    counts['parents']+=1;counts['empty']+=int(not rows)
                    for n,v in enumerate(sorted(rows,key=lambda v:sig(['h2-rank',v['donor'],v['id']]))):
                        k=v['id'];assert k not in data and v['occurrence']not in keys
                        keys.add(v['occurrence']);v['rank']=n
                        data[k]=zlib.compress(raw(v),3)
                        cell=v['src']+'/'+v['cell']
                        counts[cell]+=1
                        level[n][cell].append((sig(['h2-order',v['donor'],k]),k))
    finally:
        for q in live:q.close()
    assert seen==allowed.keys(),(len(seen),len(allowed),len(allowed.keys()-seen))
    order=[]
    for n,groups in sorted(level.items()):
        for pile in zip_longest(*[sorted(g)for k,g in sorted(groups.items())]):
            order.extend(a[1]for a in pile if a)
    assert len(data)==len(order)
    files=[];folder=W/'sourceH'
    for j in range(0,len(order),256):
        d=bytearray();rows=[]
        for key in order[j:j+256]:
            packet=data.pop(key);rows.append([len(d),len(packet),sha(packet)]);d.extend(packet)
        f=folder/f'{j//256}.bin'
        if not f.exists():put(f,d)
        assert digest(f)==sha(d)
        files.append(dict(path=f.name,sha=sha(d),rows=rows))
    state=dict(base=folder.name,items=len(order),contract=digest(W/'history-contract.json'),counts=counts,extra=sum(map(len,level[0].values())),
         failed=failed,roster=sig(order),seconds=elapsed()-started)
    print(counts,len(order),len(failed),state['extra'],physical(folder),stamp())
    publish(W/'history.json',dict(state,files=files))
def run(mode='pilot',*args):
    if mode in ('pilot','cache'):prepare(mode=='pilot')
    else:raise ValueError(mode)
