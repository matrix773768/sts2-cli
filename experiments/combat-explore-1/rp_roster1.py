"""Outcome-blind matched cohorts. Restore exactly one OD1 prefix per synthetic donor."""
from entry1 import *
from statistics import median
from itertools import cycle
def splitpool():
    data=load(ent.stock()['roster']);banned={x[0] for x in data if x[3]=='Boss'}
    slots=defaultdict(list)
    context=ent.envs()
    for u,j,i,room,enc,f,*_ in data:
        if room=='Elite':
            if u in banned:continue
            k=(room,enc,f)
        else:
            e=context[u];k=(room,enc,e['side'])
        slots[k].append((u,j,i))
    # Keep one entrance per historical ancestor even for multiple Elite visits.
    used=set();out={}
    for k in sorted(slots,key=lambda t:len(slots[t])):
        out[k]=[]
        for a in sorted(slots[k],key=lambda a:key('room',k,a)):
            if a[0] not in used:used.add(a[0]);out[k].append(a)
    return out
def layout(block,room):
    for kind in ('natural','synthetic'):
        syn=kind=='synthetic'
        shared=['persistent']*3+['open']*3+['plain'] if syn else ['natural']*7
        unique=['persistent']*4+['open']*2+['plain'] if syn else ['natural']*7
        for src in shared:yield src,['shared']
        yield unique.pop(block%7),['pair_G','pair_E']
        for j,s in enumerate(unique):yield s,['single_G','single_E']
    for _ in range(14):yield 'natural',['extra']
def allocate():
    slots=splitpool();print('strata',[(k,len(s)) for k,s in slots.items()],flush=True)
    weights=read(CD/'two.json');assert sha(CD/'two.json')=='e443811af64a159c25dfb2642845ad9440dacfa1cb9d7aad650ef42b76dda439'
    b=[('Boss',r['boss'],r['side']) for r in weights['cells']];el=sorted(k for k in slots if k[0]=='Elite')
    assert len(el)==21
    def choose(src,room,block,index,need):
        if room=='Elite':
            options=[k for k in el if len(slots[k])>=need]
            if index in (7,):return min(options,key=lambda k:(k[1]!=sorted({x[1] for x in el})[block%3],key('elite',block,index,k)))
            return min(options,key=lambda k:key('elite',block,index,k))
        p=[len(slots[k]) if len(slots[k])>=need else 0 for k in b]
        q=np.asarray(p)/sum(p)
        if src=='open':
            h=np.asarray([r['h'] for r in weights['cells']])
            q=.2*q+.8*q*h/(q@h)
        return b[int(np.searchsorted(q.cumsum(),int(key('layer',block,index)[:13],16)/2**52,'right'))]
    idx=read(U/'index.json');pool=load(idx['groups'])
    assert pool['pricing']==pin(U/'pricing.json') and idx['groups']==pin(U/'pool.json')
    assert 'revised/' in pool['parts'][14644//512]['path']
    assert load(pool['parts'][14644//512])['rows'][14644%512]['proposals'][3]['ops'][25][:5]==[4,63,152,72,80]
    with np.load(open_pin(idx['components'])) as f:
        bad=set(map(int,np.flatnonzero(f['quarantine'])))
        assert len(bad)==106 and bad=={row[0] for row in pool['hold']}
    used={r['group'] for r in obj(CD/'groups.json.gz')['rows']}
    allowed=sorted(set(range(65536))-bad-used,key=lambda i:key('supply',i))
    seq=[];seeds=set()
    for i in range(130):
        for room in TIERS:
            for j,(src,roles) in enumerate(layout(i,room)):
                need=1 if roles[0].startswith('pair') else len(roles)
                k=choose(src,room,i,j,need)
                if need==2 and int(key('coin',i,j,room)[:2],16)%2:roles.reverse()
                for pos in range(need):
                    u,shard,ix=slots[k].pop()
                    z=0
                    while True:
                        seed=int(key('B',i,room,j,pos,z)[:8],16)
                        if seed not in seeds:break
                        z+=1
                    seeds.add(seed)
                    x=ent.record(shard,ix)
                    assert x['id']==u and x['room']==room
                    seq.append(dict(block=i,entry=len(seq),env=u,loc=[shard,ix],room=room,enc=k[1],floor=x['floor'],
                        source=src,roles=roles if need==1 else [roles[pos]],seed=seed,stratum=k[2],
                        group=allowed.pop() if src!='natural' else None))
    assert len({v['env'] for v in seq})==len(seq)==130*108
    return seq
def install():
    global probe
    gc.disable();probe=ent.ActivePipe('preflight')
def validate(t):
    safe();q,x=request(t);z=probe.ask(q)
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
def main(phase):
    safe();gc.disable();p=Z/'frame.json.gz'
    if not p.exists():
        assert phase=='pilot'
        put(p,allocate())
    seq=obj(p);n=2 if phase=='pilot' else locked()['blocks']
    start=0 if phase=='pilot' else 216
    rows=seq[start:start+108*n];populate(rows);print('resolved',len(rows),flush=True)
    rows,perf=runpool(rows,validate,install,(),workers=5,batch=96)
    order=[]
    for v in rows:
        roles=v.pop('roles')
        for k in roles:
            uid=key('unit',phase,v['entry'],k)[:20]
            order.append(dict(v,unit=uid,kind=k,explore=k.endswith('_E')))
    order.sort(key=lambda r:(r['block'],key('execution',r['unit'])))
    assert len(order)==112*n and len(set(v['unit'] for v in order))==112*n
    print(put(Z/(phase+'-roster.json'),dict(frame=pin(p),list=stable(Z/(phase+'-order.json.gz'),order),blocks=n,
       rejects=[],preflight=perf,created=now().isoformat(),T=pin(CD/'two.json'),od1=pin(U/'index.json'))))
if __name__=='__main__':main(sys.argv[1])
