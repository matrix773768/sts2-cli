"""Two historical anomalies on their original math states. Diagnostic only."""
from explain3 import *
from pilot3 import qpair
def revisit():
    cfg=valid()
    prior=history('dev.gz')['groups']['L']
    out=[]
    with ExitStack() as stack:
        hosts={a:stack.enter_context(service(BUILD,a)) for a in ['G1','G2a','G3a']}
        for rank in ['228','22250']:
            r=next(x for x in prior if x['rank']==rank)
            if rank=='228':
                state=r['state']
            else:
                rec=history('screen/22250.gz')['rolls'][1]['G4']
                state=trace(hosts['G1'],r,rec)[1]
            mm={a:send(h,'menu',r,*state,'G',12,24) for a,h in hosts.items()}
            menu=mm['G1']['A']
            assert all([c[:11] for c in menu]==[c[:11] for c in v['A']] for v in mm.values())
            key=sha(raw([r['key'],state]))
            cols={}
            for a,h in hosts.items():
                ix=mm[a]['D'][0][2]
                cost=qpair(h,r,state,1,96,key,range(len(menu)),'regression')
                cols[a]=cost
                for j,q in enumerate(mm[a]['A']):
                    vals=[v['rows'][j][5:] for v in cost]
                    assert min(map(min,vals))>=0
                    out.append(dict(rank=rank,model=a,ix=j,chosen=int(ix==j),path=spell(q),drink=pot(q),prediction=q[-1]/1000,
                           actual=mean(map(mean,vals)),shift1=mean(vals[0]),shift2=mean(vals[1])))
            save(f'regression/{rank}.gz',dict(menu=mm,prices=cols,state=state))
    table('HISTORICAL.csv',out)
    print([(r['rank'],r['model'],r['path'],r['prediction'],round(r['actual'],3)) for r in out if r['chosen']])
if __name__=='__main__':revisit()
