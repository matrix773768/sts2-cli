"""Frozen registry -> independent condition tables -> paired root summaries."""
from resourceenv import *
from summres import ci,units,average,costs,U,contrasts,mean,median
from collections import defaultdict
import itertools
FOUR=('00','10','01','11')
def auditrows(label,which):
    items={};c=Counter()
    for j in range(2):
        a=get(f'read/{label}/{which}-{j}.gz')
        assert not set(items)&set(a['rows'])
        items.update(a['rows']);c.update(a['counters'])
    return items,c
def facts(z):
    return dict(hp=z['settled'],win=int(z['won']),U=U(z['settled']),paid=z['paid'],pot=z['drink'])
def emp(rows,ks):
    return {k:ci(units(rows,k))for k in ks}
def summary(a,b):
    # Compare arms on the same list of physical futures, not best-of-column.
    assert a.keys()==b.keys()
    same=[k for k in a if a[k]['win']and b[k]['win']]
    rescue=sum(a[k]['win']>b[k]['win']for k in a);lost=sum(a[k]['win']<b[k]['win']for k in a)
    return dict(n=len(a),wins=sum(x['win']for x in a.values()),vs=sum(x['win']for x in b.values()),rescue=rescue,lost=lost,
      hp=mean(x['hp']for x in a.values()),otherhp=mean(x['hp']for x in b.values()),
      pay=mean(a[k]['paid']-b[k]['paid']for k in same)if same else None,common=len(same),
      pot=sum(x['pot']for x in a.values()),otherpot=sum(x['pot']for x in b.values()),
      worst=min(a[k]['U']-b[k]['U']for k in a),hpworst=min(a[k]['hp']-b[k]['hp']for k in a))
def usecase(u):
    c=u['card']
    return f"{c['kind']}+{c['level']}@{c['cost']}[{u['min']},{u['until']}]"+(
        f"->{u['target']}/{u['enemy']}<={u['cut']}"if u['target']is not None else f"/gap>={u['debt']}")
def events(i,name,arm,receipt):
    return [dict(id=i,col=name,arm=arm,**{k:h.get(k,'')for k in
       'start born early first lead waits state at dt other public slot duplicate suggest old take'.split()})
       for h in receipt['history']]
def changes(v):
    return dict(C00=v[0],C10=v[1],C01=v[2],C11=v[3],**contrasts(v))
def rootdetail(label='a'):
    f=get('freeze.json');audit,c=auditrows(label,'score')
    rows=[];samples=[];history=[];allarms=defaultdict(dict);future=[];diagnostic=[]
    for r in f['rows']:
        name=r['id'];x=get(f'registered/{name}.gz');d=x['head'];n=d['resource'];p=x['package']
        a,b=p['a'],p['b']
        y=n['discovery'];m=y['choices'][y['pick']]['marks'][0][1]
        origin=average([[U(h)for h in t[1]]for t in n['replay']['rows']])
        cb=n['confirm'];selected=x['actual'];s=x['single']
        extra={};candidates=defaultdict(list)
        current=dict(id=name,donor=r['i'],room=r['cell'],a=a,b=b,challenger=d['challenger'],early_bad=int(origin[1]<=origin[0]),
            accepted=int(selected=='11'),selected=selected,single=s,
            A=y['action_a'],B=y['action_b'],Apath=' '.join(map(str,p['aa'])),Bpath=' '.join(map(str,p['bb'])),
            same_lead=int(p['aa'][0]==p['bb'][0]),uses=' | '.join(map(usecase,p['uses'])),
            delay=m['turn']-n['turn'],decisions=m['free'],visible=m['reveal'],
            source_shift=U(y['choices'][y['pick']]['cols'][0][2][-1])-U(y['choices'][y['pick']]['cols'][0][2][0]),
            D00=origin[0],D10=origin[1],D01=origin[2],D11=origin[3],discovery=origin[3]-origin[0],
            confirm=cb['checks'][0][0]if cb['checks']else'',over_hold=cb['checks'][1][0]if cb['checks']else'')
        for k in range(f['columns']):
            ident=f"{name}-{k}";q=get(f'score/{ident}.gz');arms=q['runs']
            grid={j:v['result']for j,v in arms.items()}
            assert q['actual']==selected and q['single']==s
            rec=audit[ident]
            for j in ['01','11']:history+=events(name,k,j,rec[j])
            gained=changes([U(grid[j]['settled'])for j in FOUR])
            t=dict(id=name,col=k,selected=selected,single=s,ticket=str(q['ticket']))
            source=dict(grid,policy=grid[selected])
            for j in [*FOUR,'X','x24','policy']:
                g=source[j];facts1=facts(g)
                allarms[j][ident]=facts1
                candidates[j].append(facts1['U'])
                for l,w in facts1.items():t[f'{l}_{j}']=w
                t[f'ms_{j}']=g['whole']/1e6
            for j in ['01','11']:
                h=rec[j]['history']
                t['state_'+j]=h[0]['state']if h else'none'
                t['dt_'+j]=h[0].get('dt','')if h else''
                if h and h[0]['state']=='accept':
                    peer=j[0]+'0';base=source[peer];alt=source[j]
                    h=h[0];pos=h['at']
                    assert alt['tape'][:pos]==base['tape'][:pos]and alt['tape'][pos]!=base['tape'][pos]
                    future.append(dict(id=name,col=k,arm=j,selected=int(selected==j),at=pos,turns=h['dt'],
                          other=h['other'],public=h['public'],old=h['old'],take=h['take'],prior=int(h['duplicate']),
                          base=base['settled'],result=alt['settled'],gain=U(alt['settled'])-U(base['settled'])))
                elif h:assert source[j]['tape']==source[j[0]+'0']['tape']
            t.update({key:v for key,v in gained.items()if key[0]!='C'})
            t['delta']=t['U_policy']-t['U_00'];t['overX']=t['U_policy']-t['U_X']
            t['same']=int(grid[selected]['tape']==grid['00']['tape'])
            samples.append(t)
        z={k:mean(v)for k,v in candidates.items()}
        current.update(changes([z[j]for j in FOUR]))
        current.update(R=z[selected],X=z['X'],x24=z['x24'],shift=current['G']-current['discovery'],
            policy=z[selected]-z['00'],vsX=z[selected]-z['X'],vs24=z[selected]-z['x24'],
            joint_single=z['11']-z[s],retrospective=z['11']-max(z['10'],z['01']),
            complementary=int(current['early']<0 and current['late']<0 and current['G']>0),
            contingent=int(current['early']<=0 and current['G']>0),
            changes=sum(1-t['same']for t in samples[-f['columns']:]))
        rows.append(current)
    assert len(audit)==len(samples)==240 and c['fights']==1440
    stats=emp(rows,'early late G extra over_late I joint_single retrospective policy vsX vs24 source_shift discovery shift confirm'.split())
    comp={k:summary(allarms['policy'],allarms[k])for k in ['00','X','x24']}
    others={k:summary(allarms[k],allarms['00'])for k in ['10','01','11','X','x24']}
    for path,t in [('ROOTS',rows),('COLUMNS',samples),('HISTORY',history),('FUTURE',future)]:export(path+'.csv',t)
    s=dict(stats=stats,outcomes=comp,forced=others,
       timing={k:costs([v['ms_'+k]for v in samples])for k in ('policy','00','X','x24')},
       admitted=[x['id']for x in rows if x['accepted']],positive=[x['id']for x in rows if x['complementary']],
       controlled=[x['id']for x in rows if x['contingent']],counts=c,
       later={j:Counter(t['state']for t in history if t['arm']==j)for j in ('01','11')},
       introduced=Counter(x['delay']for x in rows),has_other=sum(x['decisions']>0 for x in rows),
       subgroups={j:emp([r for r in rows if r['accepted']==a],['G','extra','I','policy'])for j,a in [('buy',1),('pass',0)]})
    info(save('roots.json',s),stats['policy'],stats['vsX'],s['positive'])
    return s
def readfull(label='a'):
    f=get('freeze.json');audit,c=auditrows(label,'native')
    cfg=f['arms'];names=list(cfg);rows=[];history=[];cost=[];raws=defaultdict(dict);reversals=[]
    for i,r in enumerate(f['native']):
        name=r['id'];main=int(i<30)
        a,b=[get(f'native/full/{p}/{name}.gz')for p in ('main','inverse')]
        t=a['runs']['T']['result']
        for m in names:
            x=a['runs'][m]['result'];z=facts(x);h=audit[name][m]
            history+=events(name,'entry',m,h)
            if main:raws[m][name]=z
            for arm in ('T','P','X','Z','x24'):
                y=a['runs'][arm]['result']
                if x['won']!=y['won']and m in ('whole','one')and main:
                    reversals.append(dict(id=name,arm=m,vs=arm,hp=z['hp'],base=y['settled'],won=z['win']))
            diff=next((j for j,(u,v)in enumerate(itertools.zip_longest(t['tape'],x['tape']))if u!=v),-1)
            ev=[w['resource']for *_,w in x.get('log',[])if 'resource'in w]
            trials=[q for q in ev if q['phase']=='discover']
            rows.append(dict(id=name,donor=r['i'],main=main,room=r['cell'],method=m,entry=t['proof']['binding']['entry'],
                  route=x.get('backend','P'),**z,n=len(x['tape']),lead=diff,
                  first=h['moves'][diff]if 0<=diff<len(h['moves'])else'',
                  incumbent=audit[name]['T']['moves'][diff]if 0<=diff<len(t['tape'])else'',
                  attempts=len(trials),offered=sum('discovery'in q for q in trials),
                  buy=sum(q['state']=='buy'for q in trials),later=sum(q['state']=='accept'for q in ev),
                  delta=z['U']-U(t['settled']),php=z['hp']-t['settled'],pot_delta=z['pot']-t['drink']))
            ms=a['runs'][m]['ns']/1e6;inv=b['runs'][m]/1e6
            pc=a['runs']['P']['ns']/1e6;rp=b['runs']['P']/1e6
            cost.append(dict(id=name,donor=r['i'],main=main,method=m,ms=ms,reverse=inv,avg=(ms+inv)/2,
                  vsP=(ms+inv)/(pc+rp),worst=max(ms/pc,inv/rp),over20=int(ms>20*pc or inv>20*rp)))
    importances={}
    for arm in ('whole','one','X','Z','x24','T','P'):
        for opp in ('T','P','X','Z','x24','one'):
            if arm==opp:continue
            x,y=raws[arm],raws[opp]
            by={key:ci([x[i][key]-y[i][key]for i in x])for key in ['U','win','hp','pot']}
            importances[arm+'_'+opp]=dict(results=summary(x,y),stats=by)
    def clock(m):
        data=[r for r in cost if r['method']==m and r['main']]
        return dict(**{k:costs([x[k]for x in data])for k in ['ms','reverse','avg']},
          over20=sum(x['over20']for x in data),maxP=max(x['vsP']for x in data),single=max(x['worst']for x in data))
    for path,t in [('FIGHTS',rows),('TIMES',cost),('LIVE',history)]:export(path+'.csv',t)
    answer=dict(comparison=importances,clock={m:clock(m)for m in names},counters=c,reversals=reversals,
          admissions=Counter(x['state']for x in history),rooms=Counter(x['room']for x in rows if x['main']and x['method']=='T'))
    info(save('fights.json',answer),importances['whole_T'])
    return answer
if __name__=='__main__':
    globals()[sys.argv[1]](*sys.argv[2:])
