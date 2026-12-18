"""Measure resources at the map decision, never infer them from the initial hand."""
from bank import *
from statistics import median
def setup():
    global probe
    gc.disable();probe=Pipe('preflight')
def inspect(args):
    j,items=args;safe()
    p=Z/'pre'/f'{j:03}.json.gz'
    if p.exists():
        assert obj(p)['items']==items
        return pin(p)
    data=part(j);out=[]
    for ix in items:
        x=data[ix]
        pre=probe.ask(dict(origin(x),inspect=True))
        reason=pre.get('reject',['not_map_or_unverified'])
        if 'resource' in pre:
            s=pre['resource'];assert s['floor']==x['floor']-1 and s['act']==2 and s['ascension']==10
            if pre['n']!=len(x['public']['deck']):reason.append('entry_deck')
        out.append(dict(id=x['id'],loc=[j,ix],room=x['room'],boss=x['encounter'],floor=x['floor'],pre=pre,reject=reason))
    return put(p,dict(rows=out,items=items,shard=stock()['refs'][j],program=pin(binary('preflight'))))
def main():
    safe();start=time.perf_counter();gc.disable()
    index=load(stock()['roster']);banned={r[0] for r in index if r[3]=='Boss'}
    groups=defaultdict(list);enum=defaultdict(list)
    for r in index:
        if r[3]=='Boss':enum[r[1]].append(r[2])
        elif r[0] not in banned:groups[r[4],r[5]].append(r)
    count=Counter();seeds=set()
    for key in sorted(groups,key=lambda x:len(groups[x])):
        for r in sorted(groups[key],key=lambda v:digest('elite-draw',key,v[0],v[-1])):
            if r[0] in seeds:continue
            seeds.add(r[0]);count[key]+=1;enum[r[1]].append(r[2])
            if count[key]==42:break
    assert len(groups)==21 and min(count.values())>=20
    print('roster',len(seeds),flush=True)
    files=[];people=[];bad=[];totals=Counter();support=defaultdict(list)
    with ProcessPoolExecutor(6,initializer=setup) as pool:
        for j,f in enumerate(pool.map(inspect,sorted(enum.items()))):
            files.append(f)
            for r in load(f)['rows']:
                totals[r['room']]+=1
                if r['reject']:
                    bad.append(dict(id=r['id'],room=r['room'],boss=r['boss'],floor=r['floor'],reason=r['reject']))
                else:
                    people.append(r);s=r['pre']['resource']
                    support[r['boss']].append(s['hp']/s['max'])
            if j%6==0:print(j,totals,len(people),len(bad),round(time.perf_counter()-start,1),flush=True)
    assert totals['Boss']==24628 and totals['Elite']==len(seeds)
    cuts={boss:median(support[boss]) for boss in BOSSES}
    roster=stable(Z/'usable.json.gz',people)
    rec=dict(parts=files,usable=roster,cuts=cuts,counts=totals,refused=len(bad),input=pin(Z/'stock.json'),seconds=time.perf_counter()-start)
    print(put(Z/'census.json',rec),cuts,flush=True)
    emit('rejected.json.gz',bad)
if __name__=='__main__':main()
