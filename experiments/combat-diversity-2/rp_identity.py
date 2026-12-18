"""Compare the full P0 root against native self-fill for the census. No new policy action."""
from bank import *
def setup():
    global probe
    gc.disable()
    probe=Pipe('preflight')
def group(ref):
    g=load(ref);j=g['rows'][0]['loc'][0];p=Z/'roots'/f'{j:03}.json.gz'
    if p.exists():
        assert obj(p)['pre']==ref;return pin(p)
    data=part(j);rows=[]
    for v in g['rows']:
        x=data[v['loc'][1]];assert v['id']==x['id']
        q=dict(origin(x),mode='self',seed=x['seed'])
        z=probe.ask(q);fail=[]
        if 'failure' in z:fail.append('native_origin')
        else:
            f=z['fields'];h=f['trace']
            if z['entry']!=x['public']:fail.append('public')
            if z['opening']!=x['opening']:fail.append('opening')
            if f['enc'][:2]!=[x['encounter'],x['room']]:fail.append('enc')
            if h['before']!=v['pre'].get('resource') or h['before']!=h['effective']:fail.append('timing')
            if f['cards']!=get_cards(x['public']['deck']):fail.append('attributes')
        c=x['public']['deck'];flags=[]
        if any(t['enchantments'] for t in c):flags.append('enchanted')
        if any(t[0]=='Imbued' for k in c for t in k['enchantments']):flags.append('imbued')
        if 'failure' not in z:
            r=z['fields']['trace']['before']
            if len(r['potions'])<r['belt']:flags.append('empty_slot')
            if any(t in r['relics'] for t in ('LizardTail','Wuppy')) or any('Fairy' in t for t in r['potions']):flags.append('revival')
            if r['hp']!=x['opening']['hp']:flags.append('hp_changed')
            if r['hp']>x['opening']['hp'] and 'imbued' in flags:flags.append('auto_loss')
        rows.append([v['id'],v['loc'],fail,sig(z),flags])
    return put(p,dict(pre=ref,rows=rows))
def main():
    safe();f=read(Z/'census.json');start=time.perf_counter();parts=[];counts=Counter();n=0;flags=Counter()
    with ProcessPoolExecutor(6,initializer=setup) as pool:
        for j,p in enumerate(pool.map(group,f['parts'])):
            parts.append(p)
            for u,loc,fail,h,tag in load(p)['rows']:
                n+=1;counts.update(fail);flags.update(tag)
            if j%8==0:print(j,n,counts,round(time.perf_counter()-start,1),flush=True)
    print(put(Z/'roots.json',dict(parts=parts,census=pin(Z/'census.json'),n=n,issues=counts,flags=flags,
           seconds=time.perf_counter()-start)),counts,flags)
if __name__=='__main__':main()
