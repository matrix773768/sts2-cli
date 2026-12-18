"""Select all maximum-size disjoint donor pools without any new W outcomes."""
from bank import *
from statistics import median
def elite_blocks(env,groups):
    # The two OD1 modules only expose their immutable reader here. Restore paths after import.
    sys.path.insert(0,str(OU))
    from sample import Independent,restore
    sys.path.remove(str(OU));rp_table12.RES=L
    by=defaultdict(list)
    for r in env:by[r['boss'],r['floor']].append(r)
    for k in by:by[k].sort(key=lambda r:digest('elite',r['id']))
    assert len(by)==21 and min(map(len,by.values()))>=16
    draws=[]
    for wave in range(16):
        for k in sorted(by,key=lambda k:digest('elite-wave',wave,k)):draws.append(by[k][wave])
    reader=Independent();idx=read(U/'index.json');data=load(idx['groups'])
    with np.load(open_pin(idx['components'])) as f:
        grid=f['n'];held=f['quarantine']
    req=defaultdict(list);out=[None]*len(groups)
    for j,group in enumerate(groups):req[group['group']//512].append((j,group['group']))
    for ix,items in req.items():
        shard=load(data['parts'][ix])
        for j,g in items:
            ctx=draws[j];floor=ctx['floor'];q=shard['rows'][g%512]
            assert q['group']==g
            coords=[reader.menu(t[0])[3] for t in q['events']]
            where=max(v for v in coords if v<floor)
            gap=verify_time(floor,where)
            assert (held[g]==0 or held[g]>where)
            result={};originset=set()
            for role in (0,3):
                assert grid[4*g+role,where]>0
                assert not grid[4*g+role,where+1:floor].any()
                s=restore(reader,q,role,where,False,True)
                assert all(z['floor']<floor for z in s['prefix'])
                result[s['arm']]=[s['canonical'],s['ordered'],s['gold'],[z[1] for z in s['deck']]]
                originset.update(s['donors'])
            assert originset<=set(groups[j]['donors'])
            out[j]=dict(group=g,where=where,gap=gap,arms=result,donors=sorted(originset),id=ctx['id'],floor=floor,step=s['step'])
    return out
def main():
    safe();gc.disable()
    census=read(Z/'census.json');roots=read(Z/'roots.json')
    eligible=[];issues=[];initial=[];c=Counter();layers=defaultdict(list);pilot=[];elite=[];raw=[]
    for ref,iref in zip(census['parts'],roots['parts'],strict=True):
        for r,(uid,loc,fail,h,flags) in zip(load(ref)['rows'],load(iref)['rows'],strict=True):
            assert uid==r['id'] and loc==r['loc']
            reasons=sorted(set(fail+[x for x in r['reject'] if x!='DustyTome']))
            z=r['pre'].get('resource',{});tome='DustyTome' in r['reject']
            if tome:flags.append('offered_tome')
            initial.append([r['room'],r['boss'],r['floor'],uid,z.get('hp'),z.get('max'),len(z.get('relics',[])),len(z.get('potions',[])),flags,reasons])
            if reasons:
                issues.append(initial[-1]);continue
            e=dict(id=uid,boss=r['boss'],room=r['room'],floor=r['floor'],loc=loc,ratio=z['hp']/z['max'],flags=flags,pre=r['pre'],root=h)
            eligible.append(e)
            if e['room']=='Boss':layers[e['boss']].append(e)
            else:elite.append(e)
    assert len(eligible)==roots['n']-len(issues)
    cuts={k:median(r['ratio'] for r in layers[k]) for k in BOSSES}
    for k in BOSSES:
        layers[k].sort(key=lambda r:digest('donor',k,r['id']))
        for r in layers[k]:r['side']=int(r['ratio']>=cuts[k])
    for b in range(4):
        trio=[]
        for j,k in enumerate(BOSSES):
            flag=['auto_loss','revival','offered_tome','empty_slot'][(b+j)%4]
            pool=layers[k];pos=next((i for i,r in enumerate(pool) if flag in r['flags']),0)
            trio.append(pool.pop(pos)['id'])
        pilot.append(trio)
    # Uniform reserve of natural alternate decks, then equal Boss calibration.
    flat=sorted([r for k in BOSSES for r in layers[k]],key=lambda r:digest('natural-B',r['id']))
    others=[x['id'] for x in flat[:260]];avoid=set(others)
    for k in BOSSES:layers[k]=[r for r in layers[k] if r['id'] not in avoid]
    calibration=[[layers[k][i]['id'] for k in BOSSES] for i in range(256)]
    future=sorted([x['id'] for k in BOSSES for x in layers[k][256:]],key=lambda u:digest('future',u))
    g=load(pin(Z/'groups.json.gz'))['rows']
    el=elite_blocks(elite,g[8:12]+g[1292:1548])
    assert len(el)==260
    p1=sum(calibration,[])+sum(pilot,[])+others
    allids=p1+future+[v['id'] for v in el]
    assert len(set(allids))==len(allids)
    print('usable',len(eligible),cuts,'excluded',len(issues),'gaps',Counter(x['gap'] for x in el),flush=True)
    pool=stable(Z/'environments.json.gz',{r['id']:r for r in eligible})
    meta=dict(roots=pin(Z/'roots.json'),cuts=cuts,source=pin(Z/'groups.json.gz'),pool=pool,pilot=pilot,B=others,
        calibration=calibration,probe=future[:4],future=future[4:],elite=el,
        rules=read(V/'design.json')['rules'],n=len(eligible),rejected=len(issues),salt=SALT,pre=pin(Z/'census.json'),
        gate='historical frame and raw map move, storage and pending links, exact slots; unclaimed offer ID retained',
        pilot_clock=now().isoformat(),workers=6)
    print(put(Z/'base.json',meta))
    emit('compatibility.json.gz',dict(columns=['room','boss','floor','ancestor','hp','max','relics','potions','flags','reject'],rows=initial))
    emit('refusals.json',issues)
if __name__=='__main__':main()
