"""Blind disjoint supply. Each consecutive 128 entries is source/room balanced."""
from si import *
import gc
from entry1 import request,checkroot,ent
def frame():
    data=load(ent.stock()['roster'])
    ce=[x for phase in ('pilot','main') for x in obj(CEX/(phase+'-order.json.gz'))]
    exclude={x['env'] for x in ce}
    elites=defaultdict(list);bosses={};context=ent.envs()
    for u,j,i,room,enc,f,*_ in data:
        if u in exclude:continue
        if room=='Elite':elites[u].append((u,j,i,room,enc,f))
        else:bosses[u]=(u,j,i,room,enc,context[u]['side'])
    n=12864
    order=sorted(elites,key=lambda a:(a in bosses,key('ancestor',a)))
    assert len(order)>=n
    slots=defaultdict(list)
    for u in order[:n]:
        v=min(elites[u],key=lambda r:key('visit',r))
        slots[v[3:]].append(v[:3]);bosses.pop(u,None)
    for v in bosses.values():slots[v[3:]].append(v[:3])
    for k,items in slots.items():items.sort(key=lambda r:key('room',k,r))
    assert len(bosses)>=n
    print('supply',len(elites),len(bosses),len(exclude),flush=True)
    weights=read(CD/'two.json')
    assert sha(CD/'two.json')=='e443811af64a159c25dfb2642845ad9440dacfa1cb9d7aad650ef42b76dda439'
    b=[('Boss',r['boss'],r['side']) for r in weights['cells']]
    el=sorted(k for k in slots if k[0]=='Elite')
    original=[len(slots[k]) for k in b]
    assert len(el)==21 and all(original)
    idx=read(U/'index.json');pool=load(idx['groups'])
    assert pool['pricing']==pin(U/'pricing.json') and idx['groups']==pin(U/'pool.json')
    assert 'revised/' in pool['parts'][14644//512]['path']
    assert load(pool['parts'][14644//512])['rows'][14644%512]['proposals'][3]['ops'][25][:5]==[4,63,152,72,80]
    with np.load(open_pin(idx['components'])) as f:
        bad=set(map(int,np.flatnonzero(f['quarantine'])))
        assert len(bad)==106 and bad=={row[0] for row in pool['hold']}
    used={r['group'] for r in obj(CD/'groups.json.gz')['rows']}
    used.update(x['group'] for x in ce if x['group']!=None)
    allowed=sorted(set(range(65536))-bad-used,key=lambda i:key('supply',i))
    seq=[];seeds=set(obj(Z/'reserved.json.gz'))
    for i in range(201):
        if i%25==0:safe()
        for room in TIERS:
            for j,src in enumerate(['natural']*32+['persistent']*16+['open']*16):
                cells=b if room=='Boss' else el
                p=np.array([len(slots[k]) for k in cells],dtype=float)
                if room=='Boss':p=np.array(original)*(p>0)
                p=p/p.sum()
                if src=='open' and room=='Boss':
                    h=np.asarray([r['h'] for r in weights['cells']])
                    p=.2*p+.8*p*h/(p@h)
                ix=int(np.searchsorted(p.cumsum(),int(key('layer',i,room,j)[:13],16)/2**52,'right'))
                k=cells[ix];u,shard,loc=slots[k].pop()
                x=ent.record(shard,loc);assert x['id']==u and x['room']==room
                z=0
                while True:
                    seed=int(key('battle',i,room,j,z)[:8],16)
                    if seed not in seeds:break
                    z+=1
                seeds.add(seed)
                seq.append(dict(block=i,entry=len(seq),env=u,loc=[shard,loc],room=room,enc=k[1],floor=x['floor'],
                    source=src,seed=seed,stratum=k[2],group=allowed.pop() if src!='natural' else None))
    assert len({v['env'] for v in seq})==len(seq)==25728
    return seq
def install():
    global probe
    gc.disable();probe=ent.ActivePipe('preflight')
def validate(t):
    q,x=request(t);z=probe.ask(q)
    assert 'failure' not in z,(t,z)
    h=z['fields']['trace']['before']
    if t['room']=='Boss':assert t['stratum']==int(h['hp']/h['max']>=.925)
    t.update(hp=h['hp'],max=h['max'],gold=h['gold'],root=sig(z))
    checkroot(t,z)
    return t
def populate(seq):
    sys.path.insert(0,str(OU))
    from sample import Independent,restore
    sys.path.remove(str(OU));rp_table12.RES=L
    reader=Independent();parts=load(read(U/'index.json')['groups'])['parts']
    batches=defaultdict(list)
    for t in seq:
        if t['source']=='natural':
            cs=ent.get_cards(ent.record(*t['loc'])['public']['deck'])
            t.update(h=sig(sorted(cs)),ordered=sig(cs),donors=[t['env']],where=t['floor']-1)
        else:batches[t['group']//512].append(t)
    for j,ts in batches.items():
        shard=load(parts[j])
        for t in ts:
            g=shard['rows'][t['group']%512];assert g['group']==t['group']
            upto=max(f for f in [reader.menu(a[0])[3] for a in g['events']] if f<t['floor'])
            if t['room']=='Boss':assert upto==30
            s=restore(reader,g,FOUR.index(t['source']),upto,False,True)
            assert s['arm']==t['source'] and all(v['floor']<t['floor'] for v in s['prefix'])
            t.update(codes=[z[1] for z in s['deck']],h=s['canonical'],ordered=s['ordered'],donors=s['donors'],where=upto)
def order(mode,g):
    p=path(mode,g)
    return load(read(p/'roots.json')['raw'])
def main(mode):
    gc.disable();safe();s=Z/'frame.json.gz'
    if not s.exists():
        assert mode=='pilot'
        put(s,frame())
    layout=obj(s)
    if mode=='pilot':groups=[(1,layout[:128])]
    else:
        v=plan()
        groups=[(i,layout[128+(i-1)*2560:128+(i-1)*2560+v['n']]) for i in range(1,v['g']+1)]
    seq=[t for i,rows in groups if not (path(mode,i)/'roots.json').exists() for t in rows]
    start=time.perf_counter()
    populate(seq)
    print('loaded',len(seq),time.perf_counter()-start,flush=True)
    if not seq:return
    seq,timing=runpool(seq,validate,install,(),workers=6,batch=192)
    checked={t['entry']:t for t in seq}
    for i,rows in groups:
        p=path(mode,i)
        if (p/'roots.json').exists():continue
        rows=sorted([checked[t['entry']] for t in rows],key=lambda r:key('dispatch',r['entry']))
        assert all(r['where']<r['floor'] and r['root'] for r in rows)
        ref=stable(p/'order.json.gz',rows)
        print(put(p/'roots.json',dict(raw=ref,n=len(rows),frame=pin(s),prior=pin(CD/'two.json'),od1=pin(U/'index.json'))),flush=True)
    put(Z/mode/'preflight.json',dict(**timing,total=time.perf_counter()-start))
    if mode=='pilot':
        stable(path(mode,2)/'roots.json',read(path(mode,1)/'roots.json'))
if __name__=='__main__':main(sys.argv[1])
