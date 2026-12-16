"""All six signed contrasts and both four-way cross-fits. One row per root and encounter."""
from rp_batch8 import *
from metrics7 import paired,mean,PAIRS
from statistics import fmean

def labels(block,h):
    return [[r['net'] for r in block['rows'] if r['a']==a and r['h']==h] for a in range(len(block['t']['moves']))]
def averages(block,h):
    return list(map(fmean,labels(block,h)))
def choose(train,test):
    return fmean(v for x,v in zip(train,test) if x==min(train))
def sign(x):
    return int(x>0)-int(x<0)
def contrast(a,b):
    x=[a[i]-a[j] for i,j in PAIRS]
    y=[b[i]-b[j] for i,j in PAIRS]
    d=[sign(i)*sign(j) for i,j in zip(x,y)]
    return dict(a=a,b=b,top=fmean(b)-choose(a,b),pairs=fmean(sign(i)*j/2 for i,j in zip(x,y)),
          same=d.count(1)/6,opposite=d.count(-1)/6,half=.5+fmean(d)*.5,ties=x.count(0)/6,
          coverage=1-d.count(0)/6,unique=int(a.count(min(a))==1),
          samebest=int(a.count(min(a))==b.count(min(b))==1 and a.index(min(a))==b.index(min(b))),
          opposite_top=fmean(a)-choose(b,a))
def sensitive(u):
    s=u['start']
    rel={v[0] for v in s['native_counters']}
    cards={v['kind'] for v in s['deck']}|{c for m in u['menus'] for c,_ in m['offers']}
    return sorted((rel|cards|set(s['potions'])) & set(
        'LizardTail FairyInABottle MeatOnTheBone RedSkull Pantograph BurningBlood BlackBlood MagicFlower Reaper Rupture Bloodletting Brutality Offering Combust Hemokinesis BloodForBlood Feed CentennialPuzzle Wuppy'.split()))

def row(u,x,y,case):
    t=x['t']
    a,b=averages(x,'H'),averages(y,'H')
    left,right=contrast(a,b),contrast(b,a)
    history=u['menus'][0]['history']
    r=dict(id=t['id'],seed=t['seed'],act=u['act'],enemy=t['enemy'],tier=t['enemy'].split('_')[-1],
        region=u['region'],risk=sensitive(u),history=history,A=a,B=b)
    for k in ['top','pairs','same','opposite','half','ties','coverage','unique','samebest']:
        r[k]=(left[k]+right[k])/2
    r.update(topAB=left['top'],topBA=right['top'])
    if case:
        r.update(dead=all(case['dead']),skip=all(case['skip']))
    else:
        c,d=averages(x,'N'),averages(y,'N')
        wins=[v['won'] for f in (x,y) for v in f['rows'] if v['h']=='N']
        r.update(NA=c,NB=d,dead=not any(wins),won=all(wins),variable=len(set(c+d))>1)
        # N deaths in an all-dead block cannot identify uncapped losses.
        for label,train,peer,test in [('AB',a,c,d),('BA',b,d,c)]:
            m=choose(train,test)
            r.update({k+label:v for k,v in dict(vs_mean=fmean(test)-m,vs_pick=test[history]-m,
                vs_normal=choose(peer,test)-m,normal_gain=fmean(test)-choose(peer,test),
                transfer=contrast(train,test)['half']).items()})
        for k in ['vs_mean','vs_pick','vs_normal','normal_gain','transfer']:
            r[k]=(r[k+'AB']+r[k+'BA'])/2
    return r

def world(rows,key):
    v=paired(rows,key)
    values={s:mean(mean(x[key] for x in rows if x['seed']==s and x['act']==act) for act in (1,2,3))
            for s in sorted({x['seed'] for x in rows})}
    best=max(values,key=values.get) if values else None
    return dict(v,without_best=mean(x for s,x in values.items() if s!=best),best=best)

def diagnostic(rows,keys):
    return {k:world(rows,k) for k in keys}
def memo(groups):
    reg={dbkey(x):x for x in fast(PACK)['regression']['cases']}
    stats=[]
    log={}
    for name in groups:
        lookup={}
        for letter in 'AB':
            g=name+letter
            ref=fast(donefile(g))
            assert ref['complete']
            rows=[fast(open_pin(p)) for p in ref['refs'].values() if p['path'].endswith('receipt')]
            lookup[letter]={dbkey(x['t']):x for x in rows}
            log[g]=pin(donefile(g))
        for k,x in lookup['A'].items():
            if k in lookup['B']:
                stats.append(dict(panel=name,**row(find(k[0]),x,lookup['B'][k],reg.get(k))))
    return stats,log

def evaluate(stats):
    dead=[x for x in stats if x['panel']=='target' and x['tier']=='BOSS' and x['dead']]
    new=[x for x in stats if x['panel']=='pilot']
    out={}
    keys='top topAB topBA pairs same opposite half ties coverage samebest'.split()
    for label,rows in [('dead',dead),('target',[x for x in stats if x['panel']=='target']),('pilot',new)]:
        subsets={'all':rows,'HP-sensitive':[r for r in rows if r['risk']]}
        for tier in ('ELITE','BOSS'):
            subsets[tier]=[r for r in rows if r['tier']==tier]
        if label=='pilot':
            keys+='vs_mean vs_pick vs_normal normal_gain vs_meanAB vs_meanBA transfer'.split()
            for attr in ('won','dead','variable'):
                subsets[attr]=[r for r in rows if r[attr]]
            subsets['mixed']=[r for r in rows if not r['won'] and not r['dead']]
        out[label]={s:dict(n=len(w),positive=sum(r['top']>0 for r in w),
            stable=sum(r['samebest'] for r in w),twoway=sum(min(r['topAB'],r['topBA'])>0 for r in w),
            **diagnostic(w,keys)) for s,w in subsets.items() if w}
    support=out['dead']['all']['top']
    z=out['pilot']['all']
    bad=max(z['vs_meanAB']['delta'],z['vs_meanBA']['delta'])<-1
    mechanism=out['pilot'].get('HP-sensitive')
    if mechanism and mechanism['vs_mean']['worlds']>=5:
        bad |= max(mechanism['vs_meanAB']['delta'],mechanism['vs_meanBA']['delta'])<-2
    good=(len(dead)>=32 and support['delta']>0 and support['without_best']>0 and
          z['vs_mean']['worlds']>=18 and not bad)
    return dict(report=out,expand=good)

if __name__=='__main__':
    assert len(fast(ENG/'accepted.json')['rows'])==24
    rows,refs=memo(['target','pilot'])
    result=evaluate(rows)
    print(result['expand'],result['report']['dead']['all']['top'],result['report']['pilot']['all']['vs_mean'])
    print(put5(PASS,dict(**result,rows=rows,refs=refs,time=now().isoformat())))
