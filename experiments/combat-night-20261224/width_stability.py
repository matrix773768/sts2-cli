"""Explanatory read-back only. Four disjoint groups, one common evaluation panel.
No winner selection between planning groups and no new battle engine calls.
"""
from nbase import *
from statistics import fmean
from ncp import csvtext
import deep_eval
import numpy as np
import csv, math
def ci(pairs):
    q=defaultdict(list)
    for who,v in pairs:q[who].append(v)
    a=np.array([[sum(m),len(m)] for k,m in sorted(q.items())])
    idx=np.random.default_rng(251231).integers(len(a),size=(4096,len(a)))
    s=a[idx].sum(1)
    return [float(x)for x in np.quantile(s[:,0]/s[:,1],[.025,.975])]
def readback():
    p=T/'deeper/dwide';f=T/'chance/dwide'
    setup=read(D/'WIDTH-BUDGET.json')
    assert setup['table']==fh(p/'decisions.gz')==read(p/'locked.json')['frozen']
    assert fh(f/'physical.json')==setup['proof']
    proof=read(f/'physical.json');checks=read(p/'replay/readback.gz')
    assert proof['observations']==fh(f/'observations.gz') and not proof['missing']
    assert fh(p/'done.gz')==checks['done']
    roster=read(f/'spec.gz')['roots'];samples=read(f/'observations.gz')
    plans={r['i']:r for r in read(p/'decisions.gz') if r['arm']=='W'and r['dose']=='k2'}
    assert len(plans)==len(roster)==len(samples)==72
    raw=[];groups=defaultdict(list)
    for i,fn,digest,*_ in read(p/'done.gz')['files']:
        assert digest==fh(p/fn) and i==len(raw)
        state=roster[i];m=read(p/fn);draw=m['points']['draw'];w=m['points']['W']
        assert m['ref']==sig(state) and draw!=w and len(samples[i])==24
        b={(x['j'],x['h']):x for x in m['rows']}
        diffs=[];flips=[];prices=[]
        for h in range(8):
            a,z=b[w,h],b[draw,h]
            assert a['key']==z['key']and a['key']==int(sig(['night/D2/planning/v1',m['identity'],h])[:15],16)
            diffs.append(tuple(c-d for c,d in zip(z['score'],a['score'],strict=True)))
            prices.append(z['paid']+a['paid'])
        scores=[(c['finish']-a['finish'],int(c['win'])-int(a['win']),a['resource']-c['resource'],
                 a['now']-c['now'],a['next']-c['next']) for _,a,c in samples[i]]
        assert all(a['k']==j==c['k']for j,(_,a,c)in enumerate(samples[i]))
        continuous=[fmean(x[k]for x in scores)for k in range(5)]
        root=dict(index=i,root=state['i'],master=state['row']['master'],cell=state['row']['cell'],enc=state['row']['enc'],
            card=state['paths']['draw']['witness']['card'],gain=continuous[0],win=continuous[1],saving=continuous[2],
            at_end=continuous[3],next_end=continuous[4],rescue=sum(s[1]>0 for s in scores),lost=sum(s[1]<0 for s in scores),
            even=fmean(s[0]for s in scores[::2]),odd=fmean(s[0]for s in scores[1::2]))
        for g in range(4):
            pair=diffs[2*g:2*g+2]
            x,y=(fmean(a[j]for a in pair)for j in range(2))
            if not g:
                v=plans[i]
                assert x==v['one'] and y==v['two'] and int(y>1)==v['choose2'] and int(x>1)==v['choose1']
            root.update({f'D1_{g}':x,f'D2_{g}':y,f'extra_ms_{g}':sum(prices[2*g:2*g+2])/1e6})
            flips.append(int(y>1))
            groups[g].append((root,int(x>1),int(y>1),flips[0]))
        root['votes']=sum(flips);raw.append(root)
    results=[];n=len(raw)
    for g,t in groups.items():
        for label,chosen in [('D1',lambda x,y:x),('D2',lambda x,y:y),('D2-D1',lambda x,y:y-x)]:
            vals=[(r,chosen(x,y))for r,x,y,_ in t]
            paid=[(r['master'],r['gain']*v)for r,v in vals]
            lo,hi=ci(paid)
            m=fmean(v for _,v in paid)
            results.append(dict(group=g,relation=label,roots=n,positive=sum(v>0 for r,v in vals),negative=sum(v<0 for r,v in vals),
                changed_vs_firstD2=sum(chosen(x,y)!=z for r,x,y,z in t)if label!='D2-D1'else None,
                full=m,lo=lo,hi=hi,all4096=m*n/4096,even=fmean(v*r['even']for r,v in vals),odd=fmean(v*r['odd']for r,v in vals),
                win=fmean(v*r['win']for r,v in vals),potion=fmean(v*r['saving']for r,v in vals),
                rescue=sum(r['rescue']*v for r,v in vals),lost=sum(r['lost']*v for r,v in vals)))
    with (D/'WIDTH-BUDGET.csv').open(encoding='utf-8-sig')as h:ref=next(r for r in csv.DictReader(h)if int(r['k'])==2)
    a=results[1]
    assert (a['positive'],a['rescue'],a['lost'])==tuple(int(ref[k]) for k in ('changed','rescue','loss'))
    assert math.isclose(a['all4096'],float(ref['hp']),abs_tol=1e-8)
    cases=[]
    for i,j in [(0,0),(2,1),(2,9),(9,2),(29,0),(45,0),(48,0),(50,0),(54,0),(61,0)]:
        steps=deep_eval.path('dwide',i,j,['W','draw'])
        for label,slot in (('W',1),('draw',2)):
            line=[q for q in steps if q['choice']==label]
            assert line and line[-1]['end']==samples[i][j][slot]['finish']
            assert line[-1]['win']==samples[i][j][slot]['win']
        cases.extend(steps)
    hist=Counter(r['votes']for r in raw)
    for q in results:print(q['group'],q['relation'],q['positive'],q['negative'],q['changed_vs_firstD2'],*[round(q[k],5)for k in ('full','lo','hi','even','odd','all4096')])
    print('votes',hist,'steps',len(cases),sum(x['gain']for x in raw)/n)
    tables={name:put(D/(name+'.csv'),csvtext(rows))for name,rows in [('WIDTH-SENSITIVITY',results),('WIDTH-VOTES',raw),('WIDTH-PATHS',cases)]}
    return put(D/'WIDTH-STABILITY.json',dict(readback=fh(Path(__file__)),budget=fh(D/'WIDTH-BUDGET.json'),sources=fh(p/'done.gz'),
        files=tables,votes={str(k):v for k,v in hist.items()},description='Same public 72 opportunities. Primary group 0 only. Distinct planning pairs; all groups share 24 evaluation keys for each root. Case selection post hoc. Intervals resample original ancestors for the 72.'))
if __name__=='__main__':print(readback())
