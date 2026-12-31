"""Independent readout for dev opportunity study. One site per episode, original donor clusters."""
from scope import *
import numpy as np
def recv(label,spec,j,k):
    g=spec['cases'][j]
    record=data(f"recheck/{label}/{g['name']}-{k}.gz")
    assert record['j']==j and record['col']==k and record['ticket']==ticket(label,g,k)
    z=record['runs']
    assert len(z)==len(g['paths'])and sorted(record['order'])==list(range(len(z)))
    for word,x in zip(g['paths'],z):
        assert x['tape'][:len(word)+g['at']]==g['prefix']+word
        assert x['settled']>=0 and bool(x['settled'])==x['won']
        assert strip(point(x,g['at']))==g['prior'] and x['public']==z[0]['public']
    return record
def observed(g,who):
    if who.startswith('r5'):
        lab,m=who.split('/')
        y=data(f'{lab}/{m}-{g["j"]}.gz')['result']
    else:y=old(who,g['r'])
    if y['tape'][:g['at']]!=g['prefix']:return None
    try:u=point(y,g['at'])
    except StopIteration:return None
    if strip(u)!=g['prior']:return None
    e=u.get('resource',{})
    m=e.get('challenger',u['best'])
    return g['ix'].index(m),g['ix'].index(e.get('actual',u['best']))
def classify(label,spec):
    import budgetreader as br
    p=W/f'{label}-first.csv'
    if p.exists():return rows(p)
    out=[]
    with closing(port.Paired())as probe:
        for j,g in enumerate(spec['cases']):
            o=recv(label,spec,j,0)
            start=g['at']
            for i,(word,v)in enumerate(zip(g['paths'],o['runs'])):
                seq=port.frames(g['r'],o['ticket'],v['tape'],probe,start)
                y=port.evidence(seq,v['tape'])
                assert all(y[k]==v[k]for k in y)and seq[-1]['settled']==v['settled']
                b=seq[start]['board']
                tags=[];defense=0;damage=0;pot=0;cost=0;reveals=0;ever=0
                for step,idx in enumerate(word):
                    f=seq[start+step]
                    tags.append(br.caption(f,idx))
                    item=br.parse(f,idx)
                    if item is not None:
                        c,target=item
                        defense+=c['block'];damage+=c['damage'];cost+=max(0,c['cost'])
                        ever+=int(c['card_type']=='Power')
                        reveals+=int(c['kind']in ('PommelStrike','ShrugItOff','BattleTrance','Offering','BurningPact','InfernalBlade'))
                    pot+=int(tags[-1].startswith('DrinkPotion')or'#'in tags[-1])
                out.append(dict(j=g['j'],option=i,words=' '.join(tags),attack=damage,guard=defense,potion=pot,energy=cost,reveal=reveals,power=ever,
                    mobs=sum(e['hp']>0 for e in b['enemies']),length=len(word),start_energy=b['energy'],start_hp=b['hp']))
    save(p,out)
    return rows(p)
def report(label,more=()):
    spec=data('recheck/'+label+'.gz')
    count=len(spec['cases'])
    times=[k for k in range(spec['n'])if all((OUT/f'recheck/{label}/{g["name"]}-{k}.gz').is_file()for g in spec['cases'])]
    n=len(times)//2*2
    print('columns',times,'balanced',n,flush=True)
    assert n>=2 and times[:n]==list(range(n))
    full=n==spec['n']
    words={(int(r['j']),int(r['option'])):r for r in classify(label,spec)}
    table=[];action=[];bench=collections.defaultdict(list)
    for j,g in enumerate(spec['cases']):
        tag=g['j']
        block=[recv(label,spec,j,k)['runs'] for k in range(n)]
        h=np.array([[v['settled'] for v in z]for z in block])
        d=h-h[:,:1];delta=(h>0).astype(int)-(h[:,:1]>0).astype(int)
        score=d+delta*46
        t=g['prior']
        hints=(np.array(t['grid'])[g['ix']].T)
        cheap=hints-hints[:,:1]
        raw=cheap.mean(axis=0)
        for i,x in enumerate(g['ix']):
            w,prior,source=t['options'][x]
            z=words[tag,i]
            action.append(dict(**z,turn=g['turn'],off=g['at'],cell=g['r']['cell'],n=n,orig=x,source=source,prior=prior,cheap=raw[i],
                hp=d[:,i].mean(),se=d[:,i].std(ddof=1)/n**.5,net=delta[:,i].sum(),util=score[:,i].mean(),
                hp0=d[::2,i].mean(),hp1=d[1::2,i].mean()))
        def note(m,a,b):
            # a is selected on the even fold and scored on odd, b conversely.
            co=np.array([b,a]*(n//2));ix=np.arange(n)
            item=dict(j=tag,cell=g['r']['cell'],method=m,n=n,width=len(g['ix']),even=a,odd=b,
                changed=np.mean(co>0),agreement=int(a==b),hp=d[ix,co].mean(),net=delta[ix,co].sum(),util=score[ix,co].mean(),
                positive=np.maximum(0,d[ix,co]).mean(),damage=np.maximum(0,-d[ix,co]).mean())
            table.append(item);bench[m].append((g['r']['i'],item))
        for m,i in [('T',0),('base',g['ix'].index(0)),('pilot',g['ix'].index(t['challenger'])),('cheapHP',int(np.argmax(raw))),
                    ('in_sample',int(np.argmax(d.mean(axis=0)))),('in_utility',int(np.argmax(score.mean(axis=0))))]:
            note(m,i,i)
        def pick(arr,margin=0.,penalty=0.):
            s=arr.mean(axis=0)-margin
            if penalty:s-=penalty*arr.std(axis=0,ddof=1)/len(arr)**.5
            s[0]=0.
            return int(np.argmax(s))
        for name,y in [('hp',d),('util',score)]:
            note('split_'+name,pick(y[::2]),pick(y[1::2]))
            if n>=4:note('guard_'+name,pick(y[::2],.55,.45),pick(y[1::2],.55,.45))
        for m in ['long/split','third/direct','third/more',*more]:
            t2=observed(g,m)
            for idx,suf in enumerate(['nominate','actual']):
                choice=t2[idx]if t2 is not None else 0
                note(m+'_'+suf,choice,choice)
    summary=[]
    for m,values in bench.items():
        sites=len(values);assert sites==count
        total=collections.defaultdict(lambda:np.zeros(4))
        for r in dev():total[r['i']][0]+=1
        for i,v in values:
            total[i][1:]+=np.array([v['hp'],v['net']/n,v['util']])
        z=np.stack(list(total.values()))
        weights=np.random.default_rng(120809).multinomial(len(total),[1/len(total)]*len(total),9999)
        sim=weights@z
        item=dict(method=m,sites=sites,n=n,differ=sum(x['changed'] for i,x in values),agree=sum(x['agreement']for i,x in values))
        for k,name in enumerate(['hp','win','util'],1):
            lo,hi=np.quantile(sim[:,k]/sim[:,0],[.025,.975])
            item.update({name:sum(z[:,k])/sum(z[:,0]),name+'_lo':lo,name+'_hi':hi})
        summary.append(item)
        print(m,*(round(float(item[y]),4)for y in ('differ','agree','hp','hp_lo','hp_hi','win','util')))
    stem=label.upper()+('-PLUS'if more else '')
    if full:
        save(DOC/(stem+'-SITES.csv'),table)
        save(DOC/(stem+'-SUMMARY.csv'),summary)
        save(DOC/(stem+'-MENU.csv'),action)
    else:save(W/(stem+'-n'+str(n)+'.csv'),summary)
if __name__=='__main__':report(sys.argv[1],sys.argv[2:])
