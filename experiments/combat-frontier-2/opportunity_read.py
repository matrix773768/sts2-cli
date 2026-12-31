"""Cross-price once for each actual nomination. Development only, not a policy."""
from future import *
from opportunity import styles
def fold(spec,limit):
    report=[];actions=[];skipped=[]
    for case,g in enumerate(spec['cases']):
        raw=[]
        for k in range(limit):
            name=f"recheck/opport/{g['name']}-{k}.gz"
            check=get(name)
            assert check['ticket']==ticket('opport',g,k)
            raw.append(check['runs'])
        for opt in range(1,len(g['paths'])):
            methods=[m for m,i in g['methods'].items()if i==opt]
            dif=[v[opt]['settled']-v[0]['settled']for v in raw]
            win=[int(v[opt]['won'])-int(v[0]['won'])for v in raw]
            pay=[d+46*w for d,w in zip(dif,win)]
            hp=mean(dif);utility=mean(pay)
            halves=[]
            for s in (0,1):
                a,b=pay[s::2],pay[1-s::2]
                ok=mean(a)>.55+.45*stdev(a)/math.sqrt(len(a))
                halves.append([mean(dif[1-s::2])*ok,sum(win[1-s::2])*ok,mean(b)*ok,int(ok)])
            src=g['prior']['options']
            challenger=src.index(next(x for x in src if x[0]==g['paths'][opt]))
            base=g['prior']['best']
            row=dict(case=case,action=opt,j=g['j'],cell=g['r']['cell'],off=g['at'],n=limit,near=g['index'],
                turn=g['meta'][methods[0]]['turn'],baseline=base,choice=challenger,prior=src[challenger][1]-src[base][1],
                label=src[challenger][2],promised=len(g['paths'][opt]),styles='_'.join(methods),
                hp=hp,net=sum(win),util=utility,se=stdev(dif)/len(dif)**.5,cf=mean(z[0]for z in halves),cf_win=sum(z[1]for z in halves),cf_util=mean(z[2]for z in halves),cf_pass=mean(z[3]for z in halves))
            actions.append(row)
            for m in methods:
                u=g['meta'][m]
                it=u['indices'].index(u['challenger'])
                dx,sd,gain=u['gain'][it-1]
                dy,se,v=u['outcome']
                ok=u['status']=='changed'
                assert (v>0 and dy>0)==ok
                report.append(dict(row,mode=m,admit=int(ok),pilot=dx,error=sd,first=gain,confirm=dy,disp=se,margin=v,
                    enrolled=int(u['new']),separated=int(bool(u['focus'])),active=sum(e[1]>0 for e in u['enemy'])))
    return report,actions
def go():
    spec=get('recheck/opport.gz')
    limit=min(sum((OUT/f"recheck/opport/{g['name']}-{k}.gz").exists()for k in range(spec['n']))for g in spec['cases'])
    limit-=limit%2
    assert limit>=4
    complete=limit==spec['n']
    if complete:summarize('opport',True)
    events,allp=fold(spec,limit)
    totals=[]
    for m in ['any',*styles]:
        first=allp if m=='any'else [r for r in events if r['mode']==m]
        for arm in (('all',first),('accepted',[r for r in first if r.get('admit')]),('rejected',[r for r in first if r.get('admit')==0])):
            label,obs=arm
            if not obs:continue
            stats=dict(mode=m,stage=label,n=limit,attempts=len(obs),improve=sum(max(0,r['hp'])for r in obs),harm=sum(max(0,-r['hp'])for r in obs),
                       **{k:sum(r[k]for r in obs)for k in ('hp','net','util','cf','cf_win','cf_util','cf_pass')})
            totals.append(stats)
            if label!='rejected':print(m,label,len(obs),limit,*(round(stats[k],2)for k in ('hp','net','util','improve','harm','cf','cf_win')))
    if complete:
        save(D/'OFFERS.csv',events);save(D/'COMMON.csv',allp);save(D/'GATE.csv',totals)
    for r in sorted(allp,key=lambda x:abs(x['hp']),reverse=True)[:7]:
        print(r['case'],r['j'],r['off'],r['styles'],round(r['hp'],2),r['net'],[z['mode']for z in events if z['case']==r['case']and z['action']==r['action']and z['admit']])
if __name__=='__main__':go()
