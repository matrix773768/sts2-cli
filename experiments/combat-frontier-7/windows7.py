"""Same-menu comparisons and extraction of distinct candidate pairs, with no regard to their settlement HP."""
from hub7 import *
from allocation7 import PROFILES
from pathlib import Path
def coords(r,variant,label):
    return get(W/label/variant/(r['id']+'.gz'))['result']['world']
def build(label,raw,target,study):
    meta=get(H/'jobs'/(label+'.json'))
    variant=meta['mode']
    donors=panel(meta['group'])
    totals=Counter();logrows=[];cases={}
    for r,b in donors:
        name=r['id'];t=coords(r,variant,label);control=coords(r,variant,raw)
        assert t['settled']==control['settled']and t['tape']==control['tape'],name
        totals.update(fights=1,roots=len(t['search_log']))
        for p,f in zip(t['search_log'],control['search_log'],strict=True):
            u=p['f6'];v=f['f6']
            assert u['commit']==v['commit']and p['step']==f['step']
            a=u.get('result7')
            if not a or 'test'not in a:continue
            z=v['result7']
            for key in ('pick','base','values','focus','windows','priority','prior'):
                assert a[key]==z[key],(name,key,compare.delta(a[key],z[key]))
            for j in range(2):assert a['steps'][j]==z['steps'][j]
            first=a['steps'][2];real=z['steps'][2]
            for j,k in enumerate(real['job']['indices']):
                assert first['evidence'][first['job']['indices'].index(k)]==real['evidence'][j]
            step=p['step'];test=a['test']
            full=test['full'];order=full['selection']
            word=u['offer']['words'];tags=u['offer']['kinds'];winner=a['pick']
            assert winner==full['pick']and u['commit']==word[winner]
            info=full['hints']
            total=bool(info)
            totals.update(audited=1,trigger=total,cap=int(p['stats']['steps']==192),replaced=winner!=a['base'])
            def signals(i):
                if str(i)not in info:return ['']*4
                y=info[str(i)][1]
                return [round(y[k],6)for k in ('loss','kill','hold','both')]
            for m,comp in test.items():
                if m=='full':continue
                before=comp['pick']
                diff=before!=winner
                available=set(order)!=set(comp['selection'])
                assert not diff or available
                priced=any(alt[1]!=info[k][1]for k,alt in comp['hints'].items())
                origins=[before,winner]
                line=dict(id=name,cell=r['cell'],j=step,turn=p['turn'],mode=m,active=int(total),forecastChanged=int(priced),
                    shortlist=int(available),flip=int(diff),coarse=a['base'],unmasked=winner,ablate=before,
                    add='.'.join(map(str,sorted(set(order)-set(comp['selection'])))),drop='.'.join(map(str,sorted(set(comp['selection'])-set(order)))))
                logrows.append(line)
                if diff:
                    key=(name,step,before,winner)
                    if key not in cases:
                        cases[key]=dict(id=name,cell=r['cell'],j=step,turn=p['turn'],words=[word[i]for i in origins],
                            tags=[tags[i]for i in origins],masks=[],prefix=t['tape'][:step],bounds=[signals(i)for i in origins],
                            coarse=[a['prior'][i]for i in origins],focus=order,initial=a['base'],
                            final=[a['values'][i]for i in origins])
                    cases[key]['masks'].append(m)
    kinds=sorted({x['mode']for x in logrows})
    stats=[dict(mask=k,**totals,**{field:sum(x[field]for x in logrows if x['mode']==k)for field in ('forecastChanged','shortlist','flip')})for k in kinds]
    rows=sorted(cases.values(),key=lambda row:sig([study,row['id'],row['j'],row['words']]))
    for i,v in enumerate(rows):v['index']=i
    print(totals,len(rows),[(x['mask'],x['forecastChanged'],x['shortlist'],x['flip'])for x in stats])
    log(H/(study+'.json'),dict(group=meta['group'],rows=rows,source=label))
    log(H/(study+'.gz'),logrows)
    table(target,stats)
if __name__=='__main__':build(*sys.argv[1:])
