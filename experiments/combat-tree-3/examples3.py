"""Exploratory intervention after an observed divergence. Never included in inference."""
from games3 import *
from depth3 import Through,Deep,Split
def reach(svc,r,j,codes):
    import roll8
    h,u,_,_=svc
    f,g=h.start(r,ticket(r,j));s=g.init
    for a in codes:
        ix=roll8.compare8(g,s,u,f)[a]
        nf,=h(actions=[ix])
        s,_,_,_=roll8.advance(g,s,a,u,f['board']['hp'],nf,[0]*3);f=nf
    return f,g,s
def side(svc,r,j,codes,new,which,first):
    import roll8
    h,u,p,c=svc
    f,g,s=reach(svc,r,j,codes)
    f0,=h(ticket=new,init=True)
    assert f['detail']==f0['detail']and f['board']==f0['board']and f['deck']==f0['deck']
    action=list(first);trace=[];n=1
    while len(trace)<160:
        choices=roll8.compare8(g,s,u,f)
        if not action:
            q=plan(svc,g,s,f,r['room'],which,96,n)
            n+=1;action=list(q['path'])
        a=action.pop(0);i=choices[a]
        nf,=h(actions=[i],observe=not action and n==1)
        trace.append([i,f['detail'][i],a,nf['paid'],stamp(nf['cut'])if 'cut'in nf else None])
        if 'board'not in nf:
            return dict(hp=nf['settled'],trace=trace,paid=sum(max(0,x-y)for k in trace for x,y in k[3]))
        s,fee,w,d=roll8.advance(g,s,a,u,f['board']['hp'],nf,[0]*3)
        assert fee==loss(nf) and (not action or w==d)
        f=nf
    raise RuntimeError('overrun')
def inspect(group,i,j,tag,name,do_depth):
    import backup3
    row=get('roster.gz')['data'][group][i]
    runs=get(f'plays/{group}/{i}-{j}.gz')['results']
    b,e=runs['B'],runs['E']
    idx=next(k for k,(a,d)in enumerate(zip(b['decisions'],e['decisions']))if a['path']!=d['path'])
    pick={k:runs[k]['decisions'][idx]for k in ['B','E']}
    head=b['codes'][:pick['B']['at']]
    assert head==e['codes'][:pick['E']['at']]and pick['B']['complete']
    with batch(tag)as svc:
        f,g,s=reach(svc,row,j,head)
        p=Planner(svc,g,row['room'],96,True)
        q=p.run(f,s)
        assert q['score']==pick['B']['score']
        print(i,idx,q['ix'],pick['E']['ix'],len(f['board']['bag']),q['count'],flush=True)
        assert all(a['path'][-1]==0 for a in pick.values())
        payload=dict(group=group,i=i,j=j,root=f,s=s,head=head,cards=p.cards,tree=p.tree,actions=pick,log=p.log)
        if do_depth:
            assert not q['count'].get('reselect',0)
            h,u,r,c=svc
            proxy=Through(h);d=Deep((proxy,u,r,Split(c)),g,row['room'],36000)
            d.index=[q['ix'][0],pick['E']['ix']];d.base=q
            deeper=d.run(f,s)
            print('B2',proxy.count,deeper.get('reason'),deeper.get('score'),deeper.get('count'))
            payload['depth']=dict(offers=d.index,q=deeper,cross=proxy.count)
            if deeper['complete']:
                assert int(backup3.solve(d.tree,'B')['action'])==deeper['ix'][0]
                save(f'{name}/deep-{i}.gz',dict(tree=d.tree,boards=d.cards,second=deeper))
        save(f'{name}/key-{i}.gz',payload)
        for l in range(16):
            new=number('tree3-intervention',row['entry'],j,l)
            result={a+u:side(svc,row,j,head,new,u,pick[a]['path'])for a in 'EB'for u in 'EB'}
            for a in 'EB':
                za,zb=[result[a+u]['trace'][:len(pick[a]['path'])]for u in 'EB']
                assert za==zb
                assert za[-1][4] in {stamp(w['board']) for w in p.cards}
            print(i,l,[v['hp']for v in result.values()])
            save(f'{name}/{i}-{l}.gz',dict(key=new,result=result))
if __name__=='__main__':inspect(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),'depth1',sys.argv[4],int(sys.argv[5]))
