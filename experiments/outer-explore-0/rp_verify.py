"""Independent tape audit. No imports of the menu parser, cohort labels or native event counter."""
from outer import *
from library import split
from concurrent.futures import ProcessPoolExecutor
import gc
import re
ROOT='main/menus-5e4f5354.json'
def setup():gc.disable()
def pair(deck):
    return [sum(x[0]==a for x in deck) for a in AB]
def raw(task):
    source,journal,chunk,probe=task
    tape=fast(source);parents={a['seed']:a for a in fast(tape['input'])['rows']}
    records=fast(journal);assert records['source']==source
    facts=fast(chunk);assert facts['source']==source and facts['scores']==journal
    scores={(s,i):(physical,vals,win) for s,i,physical,vals,win in records['rows']}
    c=Counter();hard=[];ids=[];pilot={};primary=[];paired=[];unknown=Counter()
    assert len(tape['rows'])==len(parents)==len(facts['rows'])
    for g,r in zip(tape['rows'],facts['rows']):
        s=g['seed'];base=parents.pop(s);id=anon(s);ids.append(s)
        assert split(s)=='train' and id==r['id'] and g['status']==base['status']==r['status']
        if s in probe:pilot[s]=sig(g)
        if 'failure' in g:
            assert not base['tape'] and base['status']=='error';c['missing']+=1;continue
        complete=g['status'] in ('Death','Boss2Clear')
        assert g['fp']==base['fp'] and g['steps']==len(base['tape'])
        if complete:
            assert g['end_hash']==sig(base['end'])
            c['old_inner_issues']+=base['inner']
        ds=g['initial'];future=iter(g['changes']);nxt=next(future,None);p=pair(ds)
        room={};prev=None;seen=set();visits=set();credits={};transactions=[];toggles=[];joint=None
        menus={(v['t'],v['target']):v for v in r['offers'] if v['source']=='standard'}
        at={};pre={}
        for v in r['offers']:
            pre.setdefault(v['t'],[]).append(v)
            if v['source']=='shop':
                for quote in v['quotes']:
                    t=quote[0];tag=t,v['slot']
                    assert tag not in at and v['visit']['exit']>=t
                    at[tag]=(v,quote)
        ix={i:(tag,num) for i,tag,num in base.get('room',[])}
        timeline={q['i']:q for q in g['outside']}
        timeline.update({f[0]:f for f in g['fights'] if f[0] not in timeline})
        fs={f[0]:f for f in g['fights']}
        # Include all steps with deck mutations, including those inside encounters.
        for i in sorted(set(timeline)|{z[0] for z in g['changes']}):
            after=p;delta=nxt and nxt[0]==i
            if delta:after=pair(nxt[1])
            if i in fs:
                _,a,fl,ty,_,_,_=fs[i];room[a,fl]=ty
                if a==2 and ty in ('Elite','Boss'):
                    if complete:
                        assert ix[i][0]==ty
                        hard.append([id,i,ty,int(p[0]>0),int(p[1]>0),ix[i][1]])
            q=timeline.get(i)
            if isinstance(q,dict):
                c['outside']+=1;names=q['menu'];choice=q['raw'];act=names[choice]
                assert base['tape'][i]==choice!=q['mask'] and len(ds)==q['n']
                here=q['act'],q['floor']
                for v in pre.pop(i,[]):
                    j=AB.index(v['target'])
                    assert [v['own'],v['mate']]==[p[j],p[1-j]]
                    assert [v[x] for x in ['hp','max','gold','act','floor']]==[q[x] for x in ['hp','max','gold','act','floor']]
                if 'shop' in q and q['shop']:
                    visits.add(here)
                    for slot,(card,price,sale) in enumerate(q['shop']['cards']):
                        if not card or card['kind'] not in AB or price>=999999:continue
                        k=card['kind'];j=AB.index(k);v,quote=at.pop((i,slot))
                        button='ShopBuyCard { idx: '+str(slot)+' }'
                        possible=any(z==button and m!=q['mask'] for m,z in enumerate(names))
                        assert quote==[i,price,q['gold'],int(possible),p[1-j],int(sale)] and v['target']==k
                        key=here,slot,k
                        if key not in credits:
                            credits[key]=i;c['new_items']+=1;assert v['t']==i
                        assert credits[key]==v['t']
                        if act==button:
                            assert possible and v['choice']==i and v['taken'] and after[j]>p[j]
                            del credits[key];c['shop_bought']+=1
                        c['quotes']+=1
                if 'cards' in q:
                    offers=[x[0] for x in q['cards']];hyp=q.get('projection')
                    strict=(len(offers)==3 and not q['bundles'] and len(names)==4 and q['mask']==None and
                        all(m==f'PickCardReward {{ idx: Some({j}) }}' for j,m in enumerate(names[:3])) and
                        names[3]=='PickCardReward { idx: None }' and hyp and not hyp[3][0] and
                        all([x[0] for x in hyp[j][0]]==[k] for j,k in enumerate(offers)) and here in room and
                        prev and prev['i']==i-1 and (prev['act'],prev['floor'])==here and
                        any(prev['menu'][prev['raw']]=='TakeReward { idx: '+str(j)+' }' and cat=='CardPick' for j,cat in prev.get('rewards',[])))
                    if (s,i) in scores:
                        physical,vals,win=scores.pop((s,i));states=q['query']['states']
                        assert choice==win==physical[vals.index(max(vals))]
                        assert physical==q['physical'] and not set(q['query'])-{'cards','maps','states'}
                        for action,state in zip(physical,states):
                            assert not set(state)&{'seed','tape','result','raw','label','future','rng'}
                            cards=[q['query']['cards'][n] for n in state['deck']]
                            assert [[x['kind'],x['level'],x['cost'],x['base_cost']] for x in cards]==ds+hyp[action][0]
                            assert [state['hp'],state['max'],state['gold']]==[q['hp'],q['max'],q['gold']+hyp[action][1]]
                        c['scores']+=1
                    if strict:
                        c['standard']+=1
                        for j,k in enumerate(AB):
                            if k not in offers:continue
                            got=choice<3 and offers[choice]==k
                            v=menus.pop((i,k));assert got==(p[j]<after[j])==bool(v['taken'])
                            assert v['chosen']==(offers[choice] if choice<3 else 'skip') and v['faces']==q['cards']
                            assert v['score_gap']==max(vals)-max(x for x,z in zip(vals,offers) if z==k)
                            if complete and p[j]==0:
                                primary.append([id,k,int(bool(p[1-j])),int(got),int(k not in seen),i])
                                seen.add(k)
                if q.get('event') and p!=after:
                    unknown[q['event'],act,'addition' if sum(after)>sum(p) else 'remove_or_swap']+=1
                prev=q
            if delta:
                ds=nxt[1];nxt=next(future,None)
                if p!=after:
                    toggles.append((i,p,after))
                    if not joint and all(after):joint=i
                p=after
        assert not pre and not at and not menus and not nxt
        assert toggles==[(h['t'],h['before'],h['after']) for h in r['changes']]
        if joint!=None:paired.append([id,joint])
        c['visits']+=len(visits);c['changes']+=len(toggles)
    assert not parents and not scores
    return c,ids,hard,primary,paired,pilot,unknown
def main():
    safe(True)
    reg=obj(Z/'register.json.gz');pilot={r['seed']:sig(r) for ref in read(Z/'pilot/tapes.json')['refs'] for r in fast(ref)['rows']}
    assert set(pilot)==set(reg['pilot'])
    manifests=read(Z/ROOT);files=read(Z/'main/tapes.json')['refs'];scores=read(Z/'main/scores.json')['refs']
    totals=Counter();allids=[];battles=[];choices=[];pairs=[];repeats={};events=Counter()
    start=time.perf_counter()
    with ProcessPoolExecutor(4,initializer=setup) as pool:
        for n,(c,ids,h,a,b,examples,u) in enumerate(pool.map(raw,zip(files,scores,manifests['parts'],[set(pilot)]*len(files))),1):
            totals.update(c);allids.extend(ids);battles.extend(h);choices.extend(a);pairs.extend(b);repeats.update(examples);events.update(u)
            if n%20==0 or n==1:print(n,round(time.perf_counter()-start,2),totals,free(),flush=True)
    assert pilot==repeats
    assert sorted(allids,key=rank)==reg['ordered'] and len(set(allids))==len(allids)
    assert totals['standard']==manifests['counts']['menu_standard'] and totals['outside']==manifests['counts']['outside']
    assert totals['scores']==37441 and totals['visits']==manifests['counts']['visits']
    print(events,totals,flush=True)
    print(put(Z/'recount.json.gz',dict(totals=totals,hard=battles,choices=choices,pairs=pairs,pilot=len(pilot),
                 hash=reg['manifest'],events=[[*k,n] for k,n in sorted(events.items())])))
if __name__=='__main__':main()
