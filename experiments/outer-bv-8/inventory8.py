"""Count physical receipts once. Reconcile independent native replay, condition-level inclusion and tensor exposure."""
from bv import *
from evidence8 import filecheck
from collections import Counter,defaultdict
from itertools import product
import keys8
def why(item):
    d=item['detail']
    if isinstance(d,str):return d
    trace=d.get('trace','unknown').strip()
    if 'RUST_BACKTRACE' in trace:return 'native panic'
    return d.get('reason') or trace.splitlines()[-1][:250]
def tally(phase,strict=False):
    rows=sorted((U/'catalog'/phase).glob('*.gz'))
    assert rows
    physical=Counter();proof=Counter();branches=Counter();roots=Counter();cells=Counter();assigned=Counter()
    builds=defaultdict(set);anc=defaultdict(set);activekeys=set();fixed=set();allb=set();edits=Counter();windows=Counter()
    cond=set();skips=Counter();causes=Counter();foes=Counter();patterns=Counter()
    worlds=[];issues=[];phases=Counter();files={};members=set();menus=0;index=[]
    stats=defaultdict(Counter);partial=0;act_by_source=defaultdict(Counter)
    for p in rows:
        obj=load(p)
        assert p.stem==f"{obj['index']:05d}" and obj['phase']==phase
        files[p.stem]=digest(p)
        assert obj['plan']==digest(U/'plans'/phase/p.name)
        seen=set()
        for s,t,key in obj['menus']:
            assert (s,t) not in seen
            seen.add((s,t));members.add(key);menus+=1
        physical.update(obj['physical']);skips.update(obj['skips'])
        for s,path,h,v,n,m in obj['worlds']:
            worlds.append(s);roots[v]+=1;roots['settled']+=n;roots['eligible']+=m
        for s,j,i,old,path,h,out in obj['branches']:
            branches['reuse' if old else 'new']+=1
            branches[out]+=1
        issues.extend(obj['excluded'])
        for f in obj['excluded']:causes[why(f)]+=1
        support=Counter()
        for v in obj['assigned']:
            k=v['arm'];s=v['seed'];a=v['act'];b=v['stage'];t=v['kind'];r=v['protocol'];q=v['accepted']
            assert v['group'] not in activekeys
            activekeys.add(v['group'])
            if k=='B':
                build,=v['builds']
                assert build not in allb
                allb.add(build)
            if k=='C':
                assert max(v['distance'])>=2 and min(v['distance'])>=1
                windows['assigned/'+str(len(v['steps']))]+=1
                if q:
                    windows['accepted/'+str(len(v['steps']))]+=1
                    edits.update(v['distance'])
            for pair in v['keys']:
                assert tuple(pair) not in cond
                cond.add(tuple(pair))
            proof.update(v['proofs'])
            n=sum(len(key) for enemy,key in v['conditions'])
            assert v['planned']>=v['attempted']>=v['verified']==n and q in [0,v['planned']]
            if q:
                assert q==n
                assert len(set(v['builds']))==len(v['builds'])
                support[r+k]+=q
                anc[k].add(s);builds[k].update(v['builds'])
                for enemy,key in v['conditions']:
                    foes[f'{k}/{a}/{r}/{t}/{enemy}']+=len(key)
                    for w in key:
                        assert w not in fixed,w
                        fixed.add(w)
            else:partial+=v['verified']
            for key in [k,r,r+k,'all','target_'+t]:
                z=stats[key]
                z['groups']+=1;z['admitted_groups']+=int(q>0)
                for label in ['planned','attempted','verified','accepted','cpu','restoration','execution']:z[label]+=v[label]
                if not q:z['rejected_cpu']+=v['cpu']
            cell=f'{k}/{a}/{b}/{r}/{t}'
            assigned[cell]+=v['planned'];cells[cell]+=q
            phases[f"{k}/{a}/{b}/{v['region']}"]+=q
            act_by_source[k][a]+=q
            patterns[v['input']]+=1
        if phase in ['training','dev']:
            sh=U/'shards'/phase/p.stem/'cache.json'
            if strict:
                assert sh.exists()
                meta=load(sh)
                assert support=={i:j for i,j in meta['count'].items() if i not in ['world','future']}
                index.append([p.stem,files[p.stem],obj['plan'],digest(sh),meta['n'],sum(support.values()),meta['worlds']])
    assert len(worlds)==len(set(worlds)) and roots['eligible']==menus
    if phase!='probe':assert worlds==roles()[phase][:len(worlds)]
    assert not proof or all(proof[g]>=0 for g in 'bc')
    assert len(fixed)==stats['all']['accepted']==stats['all']['verified']-partial
    assert sum(physical.values())==stats['all']['verified']
    if strict and phase in ['training','dev']:
        cache=load(U/'cache'/phase/'cache.json')
        assert len(cache['blocks'])==len(rows) and cache['n']==sum(r[4] for r in index)
    keys=['/'.join(map(str,z)) for z in product('ABC',[1,2],range(3),'NR' if phase!='panel' else 'N','OEB')]
    report=dict(phase=phase,worlds=len(worlds),first=worlds[0],last=worlds[-1],unique_menu_signatures=len(members),
        ledger=files,blocks=index,natural=roots,branches=branches,active=stats,act=act_by_source,physical_before_filter=physical,
        slots=assigned,covered=cells,uncovered=[k for k in keys if not cells[k]],regions=phases,enemies=foes,
        rejection=skips,causes=causes,ineligible_verified=partial,conditions=len(cond),physical_keys=len(fixed),
        quotes=proof,windows=windows,edit=edits,unique_B_registered=len(allb),unique_input=len(patterns),
        sources={k:dict(worlds=len(anc[k]),builds=len(builds[k])) for k in 'ABC'},
        shared_builds={i+j:len(builds[i]&builds[j]) for i,j in ('AB','AC','BC')},
        unique_builds=len(set.union(*builds.values())),unique_ancestors=len(set.union(*anc.values())))
    print(phase,len(worlds),stats['all']['accepted'],len(cond),len(issues),causes.most_common(3),flush=True)
    if strict:
        filecheck(OUT/(phase+'-production.json'),report)
        filecheck(OUT/(phase+'-excluded.json.gz'),dict(rows=issues))
    return dict(worlds=set(worlds),menus=members,builds=set.union(*builds.values()),keys=fixed,condition=cond)
def runall():
    from itertools import combinations
    ref=load(U/'reservation.json')
    history=load(U/'prior.json')['reserved']
    reserved=ref['reserved']
    for name in ('seed','low32','master','canon'):
        values={x[name] for x in reserved}
        assert len(values)==len(reserved) and values.isdisjoint(x[name] for x in history)
    tab=keys8.table()
    low={int(v)&0xffffffff for v in tab.ravel()}
    assert len(low)==tab.size and low.isdisjoint(x['low32'] for x in history+reserved)
    data={k:tally(k,True) for k in ['training','dev','panel']}
    overlap={}
    for a,b in combinations(data,2):
        records={k:len(data[a][k]&data[b][k]) for k in data[a]}
        assert not any(records[k] for k in ('worlds','keys','condition'))
        overlap[a+'/'+b]=records
    filecheck(OUT/'audit-overlap.json',dict(reserved=len(reserved),keys=len(low),rechecked=overlap))
if __name__=='__main__':
    if sys.argv[1]=='final':runall()
    else:tally(sys.argv[1])
