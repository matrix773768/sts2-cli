from force4 import *
def field(j,m):return get(W/f'field/{m}-{j}.gz')['result']
def freeze():
    tasks=[];challengers=[];high=[]
    groups={m:[]for m in 'RO'}
    for j in range(len(dev())):
        y=field(j,'F')
        for m in 'RO':
            alt=field(j,m)
            if y['tape']==alt['tape']:continue
            z=next(z for z,(a,b)in enumerate(zip(y['tape'],alt['tape']))if a!=b)
            assert y['log'][z]['state']==alt['log'][z]['state']
            groups[m].append((y['settled']-alt['settled'],j,z))
        for z,b in enumerate(y['log']):
            t=b['ledger']
            if t['online_edges']or not t['evaluated']or z==0 or len(b['rank'])<2:continue
            best,other=sorted(b['rank'],key=lambda a:(round(a[2],7),a[1],a[0]))[:2]
            if best[0]!=b['a']or max(abs(best[2]),abs(other[2]))>=300:continue
            high.append((other[2]-best[2],j,z,other[0]))
    def case(key,m,item,k):
        gap,j,z=item
        t=field(j,'F');opp=field(j,m)
        return dict(key=key,j=j,z=z,reference=m,gap=gap,arms=[y['tape'][:z+1]for y in (t,opp)],count=k)
    for diff in sorted(groups['R'],key=lambda v:(-abs(v[0]),v[1]))[:6]:
        tasks.append(case('R'+str(diff[1]),'R',diff,10))
    opts=[v for v in groups['O']if v[1]!=33]
    for i,q in enumerate([min(opts),max(opts)]):tasks.append(case('loss'if not i else 'gain','O',q,12))
    gap,j,z,a=max(high)
    t=field(j,'F')['tape']
    tasks.append(dict(key='sure',j=j,z=z,reference='runner_up',lead=gap,arms=[t[:z+1],t[:z]+[a]],count=10))
    x=next(q for q in get(old.D/'OFFLINE-LOCK.json')['plan']['groups']if q['j']==33)
    paths=x['paths'][:2]
    for m,path in zip('FO',paths):assert field(33,m)['tape'][:len(path)]==path
    tasks.append(dict(key='pin',j=33,z=0,reference='O',arms=paths,count=24))
    print([(a['key'],a['j'],a['z'],a.get('gap'))for a in tasks])
    lock('CHECKS',dict(tasks=tasks,config=F,label='retrospective development contrasts only',
        rule='first F vs R disagreements, up to 6 by absolute field difference then j. Most harmed and most helped vs O except 33. Widest affordable non-root margin with no live probe, exclude death-sized scores. Full known scripts for 33. Other words include matching public prefix through first divergent action. Two independent controllers after each intervention. All fresh pairs 100+k. Exclude smoke number 0.',
        population=groups,high=len(high),T=fac.live_bin('confirm1')),[HOST/f'build/{TAG}/pin.json',be.ten.OUT/'freeze.json'])
if __name__=='__main__':freeze()
