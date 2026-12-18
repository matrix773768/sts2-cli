"""Count original permanent fields by native ID, without constructing or playing more fights."""
from rp_compile import *
def main():
    safe();ref=read(B/'rep22_act2_1.json')
    marker=B/'classification.json'
    if not marker.exists():
        work=B/('classify'+str(time.time_ns()));shutil.copytree(B/ref['dir'],work)
        register(work,'catalog',D1/'catalog.rs')
        # Independent target. No changes to locked executables or their source roots.
        files=compile_rs(work,['catalog'],B/'lookup')
        put(marker,dict(parent=pin(B/'rep22_act2_1.json'),binary=files['catalog'],source=sha(D1/'catalog.rs')))
    rec=read(marker);assert sha(D1/'catalog.rs')==rec['source']
    lookup=dict(row.split() for row in subprocess.check_output([open_pin(rec['binary'])],text=True).splitlines())
    owners=Counter();types=Counter();ench=Counter();stats=Counter();cross=Counter();natural=Counter();uses=defaultdict(set)
    full=set();indices=[];by_id={}
    for p in read(Z/'stock.json')['refs']:
        for x in load(p):
            uid=x['id'];assert uid not in by_id
            cards=x['public']['deck'];flags=set()
            for c in cards:
                kind=c['kind'];who=lookup[kind];natural[kind]+=1;owners[who]+=1
                if who not in ('Ironclad','Unassigned'):cross[kind]+=1;flags.add('cross_character')
                if c['level']:flags.add('upgraded')
                if c['level']>1:flags.add('multiple')
                if c['enchantments']:flags.add('enchanted')
                if c['cost']!=c['base_cost'] or c['cost_modifiers']:flags.add('modified_cost')
                if c['cost']<0:flags.add('negative_cost')
                if c['affliction']!='None' or c['variables']:flags.add('extra_state')
                for k,v in c['enchantments']:ench[k]+=1
            flags.update(['multi_relic'] if len(x['public']['relics'])>1 else [])
            types.update(flags);by_id[uid]=sorted(flags);full.add(sig(sorted(sig(c) for c in cards)))
    idx=read(Z/'roster.json');eligible=load(idx['eligible'])
    for u,j,n,h,h2,ps,flags,f in eligible:indices.append([u,j,n,h,h2,by_id[u]])
    stock={u:h for u,j,n,h,h2,flags in indices};assert len(stock)==24628
    for t in load(read(Z/'lock.json')['dispatch']):
        if t['arm']=='natural':stats.update(by_id[t['i']])
    data=read(U/'bank.json');syn={r['name'] for r in data['cards']}
    outcome=dict(native=pin(marker),eligible=idx['eligible'],index=stable(Z/'nat-audit.json.gz',indices),n=len(eligible),
       names=len(natural),types=types,selected_standard=stats,instances=owners,cross=cross,enchantments=ench,
       catalog_owners=dict(Counter(lookup[k] for k in syn)),full_public=len(full),canonical=len(set(stock.values())))
    table('identity.csv',[dict(name=k,instances=v,owner=lookup[k]) for k,v in sorted(natural.items())])
    emit('identity.json',outcome);print(outcome,flush=True)
if __name__=='__main__':main()
