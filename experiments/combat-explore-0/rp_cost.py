"""Explanatory cross-tabs only. Preserve the frozen 128-root estimate, including terminal ties."""
from cards import *
from statistics import fmean
from rp_summary import summarize
from concurrent.futures import ProcessPoolExecutor
import gc
def setup():gc.disable()
def audit(ref):
    d0=fast(ref);w=fast(d0['world']);out=[];bins=defaultdict(Counter)
    for arm,a in w['a'].items():
        n='W' if arm==W else arm
        v=a['world'];g=v['settled'][0]['room'];bs={b['step']:b for b in a['info']['b_receipts']}
        for q in v['search_log']:
            t=q['step'];r=d0['rows'][arm][t]
            b=bs.get(t);o=q['options'];scores=q.get('scores')
            idx=q.get('chosen',q.get('chance_override'))
            top=b['chosen'] if b else q.get('chosen',q.get('score_only'))
            h=bins[n,g];h['roots']+=1;h['options']+=len(o);h['prefixes']+=len(q['prefixes'])
            h['ordinary']+=int('chosen' in q);h['scored']+=int(bool(scores));h['quotes']+=int(bool(b and b['quote']!=None))
            h['routed']+=int(b!=None);h['override']+=int(bool(b and b['applied']))
            h['single']+=int(idx==None);h['different_first']+=int(r['raw']!=q['actor'])
            h['different_deployed']+=int(idx!=None and idx!=top)
            h['first_differs_best']+=int(top!=None and o[top]['actions'][0]!=r['raw'])
            h['not_tried']+=int(q['stats']['legal']>q['stats']['root_tried'])
            h['all_fatal']+=int(bool(o) and all(x['end'].get('terminal') and x['end']['hp']<=0 for x in o))
            ls=legal(r)
            if any(h[2]=='Power' or h[0] in DRAW or h[0] in STR for h in ls.values()):
                out.append(dict(role=n,id=anon(d0['seed']),step=t,room=g,actor=q['actor'],actor_card=ls.get(q['actor']),
                    top=top,score=scores[top] if scores else None,top_first=o[top]['actions'][0] if top!=None else None,
                    quote=b['quote'] if b else None,override=b['applied'] if b else None,deployed=idx,
                    actual=r['raw'],actual_card=ls.get(r['raw']),options=len(o),barriers=len(q['prefixes'])))
    return dict(bins),out
def main():
    safe(True);refs=read(Z/'main/routes.json')['refs']
    agg=defaultdict(Counter);details=[]
    with ProcessPoolExecutor(4,initializer=setup) as pool:
        for bins,o in pool.map(audit,refs,chunksize=4):
            for k,v in bins.items():agg[k].update(v)
            details.extend(o)
    table('search.csv',[dict(role=n,room=g,**v) for (n,g),v in sorted(agg.items())])
    emit('receipts.json.gz',details)
    data=[];slices=defaultdict(list);act=defaultdict(Counter)
    for stage in ('main','extra','confirm'):
        for ref in read(Z/stage/'forks.json')['refs']:
            o=fast(ref);r=o['r'];record=dict(panel=stage,id=r['id']);v=o['root']['candidates'];state=[]
            for c in v:
                b=c.get('endpoint',{});f=c['id'][0]
                t='first' if not b else 'C' if not b.get('terminal') else 'kill' if b['hp']>0 else 'death'
                record[f+'_type']=t;record[f+'_hp']=b.get('hp');record[f+'_powers']=b.get('powers')
                record[f+'_enemies']=[x['hp'] for x in b.get('enemies',[])] if t=='C' else None
                state.append(t)
            record['outcome']='+'.join(state)
            data.append(record)
    table('endpoints.csv',data);ep={(r['panel'],r['id']):r for r in data}
    with (OUT/'roots.csv').open(encoding='utf8') as f:roots=list(csv.DictReader(f))
    for r in roots:
        for k in ('delta','sd','cpu','dwin','dpot','delta_hat'):r[k]=float(r[k]) if r[k] else None
        for k in ('rise','fall','keys','current_draw','alt_draw','current_later','alt_later'):r[k]=int(r[k])
        p=r['panel'];label=r['stratum'];d=r['direction'];w=r['window']
        verdict=ep[p,r['id']]['outcome']
        key=p,label,d,w
        slices[key+('boundary',verdict)].append(r)
        if verdict=='C+C':slices[key+('gap_both_C',r['band'])].append(r)
        obs=act[key];obs['roots']+=1;obs['pairs']+=r['keys']
        for k in ('current_draw','alt_draw','current_later','alt_later'):obs[k]+=r[k]
        obs['same_all_keys']+=int(r['sd']==0 and r['delta']==0)
        obs['same_endpoint_type_terminal']+=int(verdict in ('kill+kill','death+death'))
        obs['negative_three']+=int(r['all_negative']=='1')
        obs['positive_against_three']+=int(r['all_negative']=='1' and r['delta']>0)
    table('boundaries.csv',[summarize(k,v) for k,v in sorted(slices.items())])
    table('activity.csv',[dict(panel=p,label=l,direction=d,window=w,**a) for (p,l,d,w),a in sorted(act.items())])
    print(len(details),len(data),flush=True)
if __name__=='__main__':main()
