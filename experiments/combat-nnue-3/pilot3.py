"""Offline switch ABI tests and blinded, paired continuation pilot."""
from bridge3 import *
from sources3 import training
from statistics import mean
BUILD='v1'
def qpair(h,r,s,teacher,n,key,choices,phase):
    mask=sum(1<<k for k in set(choices))
    out=[]
    for rep in range(2):
        salt=number('rescore3',phase,key,rep)
        a=send(h,'value',r,*s,'price',teacher,n,salt,mask)['Q']
        assert sorted(set(choices))==[z[0] for z in a]
        out.append(dict(salt=salt,rows=a))
    return out
def delta(a,i,j):
    d=[]
    for item in a:
        by={r[0]:r[5:] for r in item['rows']}
        if min(min(by[i]),min(by[j]))<0:return None
        d.append(mean(by[i])-mean(by[j]))
    return d
def sample():
    old=history('dev.gz')['groups']['L']
    a=[next(r for r in old if r['rank']==i) for i in ['228','22250','25674','17210','11970','11226','16690','32442']]
    v=[r for r in training() if r['split']==1 and r['room']=='Normal']
    seen=set()
    for r in v:
        if r['master'] in seen:continue
        seen.add(r['master'])
        a.append(dict(r,key=r['entry'],rank='tune'+str(len(seen)),enemy=r['enc']))
        if len(seen)==8:break
    return a
def switch(h,a):
    with service(PREV/'r2') as old:
        checks=[]
        for r in a[:4]:
            rank=r['rank']
            b=history(f'L/{rank}.gz')['rolls'][0]['G']
            frames=trace(old,r,b)
            for s,d in zip(frames,b['steps'],strict=True):
                m=send(h,'menu',r,*s,'G',12,24)
                base=send(old,'menu',r,*s,'G',12,24)
                assert m['A']==base['A'] and m['D'][0][:17]==base['D'][0][:17]==d[:17]
                checks.append([rank,d[:17]])
        r=a[0]
        s=r['state']
        for salt in range(3701,3801):
            rec=[send(h,'value',r,*s,'ws',v,1,salt,1) for v in (0,1)]
            if rec[0].get('W')!=rec[1].get('W'):break
        else:raise AssertionError
        witnesses=[]
        for role in [0,1,0]:
            for mode in ('ws','wc','wp'):
                u=send(h,'value',r,*s,mode,role,1,salt,1)
                assert rec[role]['Q']==u['Q'] and rec[role]['W']==u['W']
                f=u['Q'][0]
                cost=f[3]
                moves=[f[1:3]]
                for st,w,l,paid,total,*state in u['W']:
                    cmd='G' if role else 'mu'
                    z=send(old,'menu',r,*state,cmd,12,24)['D'][0]
                    assert z[0]==st and z[3:6]==[w,l,paid] and total==cost
                    moves.append([w,l])
                    cost+=paid
                tr=send(h,'play',r,*s,0,salt,*(i for move in moves for i in move))
                assert tr['B'][0][0]==1 and tr['S'][1:]==[w[5:] for w in u['W']]
                assert cost==f[-1]==sum(c[0] for c in tr['C'])
                witnesses.append(dict(teacher=role,route=mode,paid=cost,actions=moves))
        idx=next(i for i,(x,y) in enumerate(zip(rec[0]['W'],rec[1]['W'])) if x!=y)
        print('cold',len(checks),'sentinel',salt,idx,[(z['W'][idx][:5],z['Q'][0][-1]) for z in rec])
        save('sentinel.gz',dict(checks=checks,rank=r['rank'],salt=salt,first=idx,witnesses=witnesses,records=rec))
def pilot():
    a=sample()
    save('pilot/plan.gz',dict(rows=a,tickets=24,repeat=2,independent=48,sha=verify_weight('G1'),exe=pin(executable(BUILD))))
    with service(BUILD) as h:
        switch(h,a)
        cases=[]
        clocks=defaultdict(list)
        for pos,r in enumerate(a):
            rec=[]
            for i in range(2):
                order=['G','T','TG']
                if (i+pos)%2:order.reverse()
                salt=number('pilot3',r['key'],i)
                battles={k:battle(h,r,k,12,24,salt) for k in order}
                for k,b in battles.items():
                    assert b['won']
                    clocks[k].append(b)
                rec.append(battles)
            b=rec[0]['G']
            crossed=False
            for j,(s,d) in enumerate(zip(trace(h,r,b),b['steps'],strict=True)):
                if d[13]:
                    u=send(h,'cross',r,*s,24)
                    x=u['X']
                    ix=[min(range(len(x)),key=lambda z:x[z][i]) for i in [7,8,9]]
                    assert ix[0]==d[2] and u['C'][0][2]==0
                    for k in (1,2):
                        if u['C'][0][k-1]:ix[k]=0
                    key=sha(raw([r['key'],s]))
                    shifts=[qpair(h,r,s,k,48,key,ix,'S') for k in [0,1]]
                    cases.append(dict(rank=r['rank'],pos=j,crossed=crossed,ix=ix,menu=x,quotes=shifts,cuts=u['C'],state=s))
                crossed|=bool(d[7])
            save('pilot/'+r['rank']+'.gz',rec)
            print('root',pos,r['rank'],len(cases),flush=True)
        save('pilot/prices.gz',cases)
        sums={k:dict(hp=mean(v['paid'] for v in seq),ms=mean(v['wall'] for v in seq)/1e6,cpu=mean(v['cpu'] for v in seq)/1e6) for k,seq in clocks.items()}
        changed=[q for q in cases if q['ix'][1]!=q['ix'][2]]
        diffs=[delta(q['quotes'][1],*q['ix'][1:]) for q in changed]
        print(sums,len(changed),[round(mean(v),2) if v else None for v in diffs])
        save('pilot/summary.json',dict(arms=sums,menus=len(cases),changed=len(changed),diffs=diffs))
if __name__=='__main__':pilot()
