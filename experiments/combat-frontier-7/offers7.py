"""Diagnose proposal influence on identical underlying search menus. No after-outcome filtering."""
from hub7 import *
from passage7 import hint,profile,supply
def make():
    g=get(H/'perf/shelves.gz')
    base='L_full_0_6';rows=[];seen={}
    for mode,arm in g.items():
        if mode==base:continue
        for a,b in zip(arm,g[base],strict=True):
            if a['t']==b['t']:continue
            name=a['r']['id'];assert b['r']['id']==name
            worlds=[get(W/'shelves'/k/(name+'.gz'))['result']['world']for k in [mode,base]]
            p,q=next((p,q)for p,q in zip(*(w['search_log']for w in worlds))if p['f6']['commit']!=q['f6']['commit'])
            step=p['step']
            assert q['step']==step and b['t'][:step]==a['t'][:step]
            for k in ('options','scores','prefixes','actor'):assert p.get(k)==q.get(k),(name,k)
            assert p['f5']['commit']==q['f5']['commit']
            us=[p['f6'],q['f6']];words=[f['commit']for f in us]
            original=[i['actions']for i in p['options']]
            key=sig([name,step,words])
            if key not in seen:
                t=dict(id=name,j=step,cell=a['r']['cell'],prefix=a['t'][:step],words=words,turn=p['turn'],
                   index=len(rows),masks=[],fullMenu=sig(original),count=len(original),spent=p['stats']['steps'],
                   route=[original.index(x)if x in original else None for x in words],
                   tags=[u['offer']['kinds'][u['pick']]for u in us],hp={base:b['r']['hp']})
                rows.append(t);seen[key]=t
            t=seen[key];t['masks'].append(mode)
            t['hp'][mode]=a['r']['hp']
    print(len(rows),Counter(len(r['masks'])for r in rows),len(set(r['id']for r in rows)))
    log(H/'offers.json',dict(group='hard',rows=rows))
def revisit(name,level='16'):
    n=int(level)
    reports=[]
    for o in get(H/'offers.json')['rows']:
        z=get(W/'shelves/L_full_0_6'/(o['id']+'.gz'))
        world=z['result']['world']
        root=next(l for l in world['search_log']if l['step']==o['j'])
        td=tick()
        for k,i in enumerate(o['route']):
            if i is None:continue
            b=root['options'][i]['end']
            if b.get('terminal'):continue
            target=supply.native(b)
            if target is None:continue
            z,u,terms=target
            for mask in ['full']+[m.split('_')[1]for m in o['masks']if not m.startswith('L_score')]:
                data=[hint(target,mask,3,976413+slot*723469)for slot in range(n)]
                better=hint(target,mask,32,321711)
                summaries=[p['loss']for p in data]
                reports.append(dict(idx=o['index'],id=o['id'],j=o['j'],act=k,route=i,mask=mask,
                    net=root['scores'][i],hp=b['hp'],target=u.hp,energy=terms[0].energy,pressure=terms[0].incoming,
                    exposed=u.exposed,strength=u.strength,countdown=u.clock,bag=len(z.mix),pile=len(z.discard),
                    top=','.join(c['kind']for c in b['top']),original=summaries[0],average=st.fmean(summaries),
                    spread=st.pstdev(summaries),larger=better['loss'],kill=better['kill'],joint=better['both']))
        print(o['index'],(tick()-td)/1.e9,flush=True)
        pulse('revisit')
    table(name,reports)
if __name__=='__main__':
    if sys.argv[1]=='make':make()
    else:revisit(*sys.argv[1:])
