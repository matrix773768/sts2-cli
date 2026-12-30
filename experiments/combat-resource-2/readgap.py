
"""Disagreement on identical external conditions. Diagnostics, never used to select."""
from budgetenv import *
from statistics import mean,stdev
from collections import Counter
import csv,math
def gap():
    d=get('scored.gz');data=get('read/cold/score.gz')['rows']
    rows=[];memos={}
    for g in d['cases']:
        if 'match2'not in g['index']:continue
        x=g['head'];n=x['resource'];key=g['id']
        j=g['index']['match2'];p=n['pool'][int(j)];q=n['pool'][n['source']]
        a=[];b=[];pre=[];observed=0;used=0;unspent=0;realized=0
        for z in data[key]:
            t=z[j];u=z['A'];a.append(t['u']-u['u'])
            pv=lambda w:w['por']+46*(w['por']>0)
            b.append(pv(t)-pv(u))
            if t['energy']is not None and t['refenergy']is not None:
                pre.append(t['energy']-t['refenergy'])
                if pre[-1]>0:
                    observed+=1
                    used+=t['charged']>t['refenergy']
            seen=[col['probe'][min(2,p['left']-q['left'])]['word']for col in n['probe']if col]
            realized+=any(w and w==t['uses'][:len(w)]for w in seen)
        gate=lambda v:int(mean(v)>.6+.2*stdev(v)/math.sqrt(len(v)))
        named=n['methods']['match2']['quote']
        rows.append(dict(id=key,donor=g['r']['i'],accept=int(named['ok']),uncovered=int(not p['covered']),
            ref=' '.join(q['words']),B=' '.join(p['words']),reflead=int(q['path'][0]==n['aa'][0]),
            fullA=int(n['source']==n['anchor']),opportunity=p['left']-q['left'],usable=len(pre),observed=observed,
            spent=used,repeat=realized,distinct=int(j!=g['index'].get('demand')),pilot=named['discover'][0],confirm=named['confirm'][0],
            POR=mean(b),T=mean(a),por_gate=gate(b),t_gate=gate(a),se=stdev(a)/math.sqrt(len(a)),
            gross=mean(a)if named['ok']else 0,delta_b=mean(b)-named['discover'][0],delta_t=mean(a)-mean(b)))
    export('GAP.csv',rows)
    for label,l in [('all',rows),('outside',[z for z in rows if z['uncovered']]),('rejected_positive',[z for z in rows if z['T']>0 and not z['accept']])]:
        memo={k:sum(z[k]for z in l)for k in ('fullA','reflead','observed','usable','spent','repeat','distinct','por_gate','t_gate','accept')}
        memo.update(size=len(l),positive=sum(x['T']>0 for x in l),switch=sum((x['T']>0)!=(x['POR']>0)for x in l),
            above=sum(x['T']>x['se']+1e-8 for x in l),opposite=sum(x['POR']*x['T']<0 for x in l))
        memos[label]=memo;info(label,memo)
    save('gaps.json',memos)
if __name__=='__main__':gap()
