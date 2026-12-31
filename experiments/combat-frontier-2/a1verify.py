"""Fresh assignment audit from independent physical primitive observer.
No conditioning of the score or slot assignment on observed actions or outcomes.
"""
from fresh import load,order,tag,unpack,tickets,span,U
from duolive import *
def names(z,i,a):
    p=U/f'check-{z:02}-{i}-{a:02}.csv'
    return p,p.with_suffix('.valid')
def verify_batch(lab,pl,z,i,a):
    ps=[tag(x,z,i,a)for x in 'TDP']
    p,d=names(z,i,a)
    if d.is_file():
        u=read(d)
        assert u['sha']==digest(p)and u['inputs']==[digest(c)for c in ps]
        return True
    if not all(c.with_suffix('.ok').is_file()for c in ps):return False
    ready()
    data=[];ledger={};hits=0
    # Reissue both public decision policies on one entire prespecified block.
    observer=Script(i,a,['D21','M21'])if not z else None
    try:
        for (s,n),(s1,n1,t),(s2,n2,x),(s3,n3,y) in zip(tickets(pl,i,a,z),*map(unpack,ps),strict=True):
            assert s1==s2==s3==s and n1==n2==n3==n==op.seed(s,7 if i==7 else 19,a)
            assert 'pass_to_native'not in t and 'error'not in t and t['arm']=='S'
            assert set(x)=={'D21','M21'}and set(y)=={'P'}
            rec=dict(z=z,i=i,a=a,master=s,n=n)
            ref=None
            for mode,member in {'T':t,**x,**y}.items():
                tape=member['tape']
                frames=lab(seed=n,init=True,actions=tape)
                if ref is None:
                    ref=frames[0]
                assert ref==frames[0] and tape==[v['index'] for v in frames[1:]]
                ctr=collections.Counter()
                g,paid,hist=op.replay(n,frames,ctr)
                if 'root'not in rec:rec['root']=op.rid(g)
                assert rec['root']==op.rid(g)and ctr['win']+ctr['death']==1
                hp=frames[-1]['settled'] if ctr['win']else 0
                assert hp==(70-paid if ctr['win']else 0) and 0<=paid<=64
                if mode=='T':
                    assert hp==t['settled']and ctr['death']==int(t['death']) and sum(t['paid'])==paid
                    emph=0
                    for q,(off,st,path,fee)in zip(t['quotes'],hist,strict=True):
                        choices=menu4(a,q)
                        assert choices[q['j']]==decode4(a,q['path'])==path and len(path)==q['length']and fee==q['fee']
                        k=(q['state'],*vector(q['turn']-1,st))
                        action=(q['j'],tuple(choices),q['quote'])
                        if k in ledger:hits+=1
                        assert ledger.setdefault(k,action)==action
                        emph+=len(choices)
                    rec.update(t_ns=t['e58_ns']+t['gate_ns'],options=emph)
                else:
                    assert (member['won'],member['hp'],member['loss'],member['root'])==(ctr['win'],hp,paid,rec['root'])
                    for key,arr in (('start',ref),('end',frames[-1]),('history',hist)):
                        assert op.sha(op.raw(arr))==member[key]
                    if mode=='P':rec.update(p_sec=member['cost']['wall'])
                    if mode!='P' and observer is not None:
                        turn=0
                        for off,st,path,fee in hist:
                            assert observer.costs(vector(turn,st))[mode][:2]==(path,fee)
                            turn+=int(path[-1]=='E')
                for k,v in zip(('hp','win','loss','steps','segments'),(hp,ctr['win'],paid,len(tape),len(hist))):
                    rec[mode+'_'+k]=v
            data.append(rec)
    finally:
        if observer is not None:observer.close()
    assert len(data)==span
    save(p,data)
    dump(d,dict(sha=digest(p),inputs=[digest(x)for x in ps],worlds=len(data),shared=hits,states=len(ledger),
         wall=[read(c.with_suffix('.ok'))['wall'] for c in ps],when=now()))
    print(z,i,a,len(ledger),hits,flush=True)
    return True
def go(follow):
    pl=load()
    todo=order()
    deadline=datetime.datetime.fromisoformat('2026-12-30T23:51:00+00:00')
    with closing(op.Lab())as lab:
        while todo:
            todo=[c for c in todo if not verify_batch(lab,pl,*c)]
            if not follow or not todo or datetime.datetime.now(datetime.timezone.utc)>=deadline:break
            ready(False)
            time.sleep(120)
    print('pending',len(todo),flush=True)
if __name__=='__main__':go('follow'in sys.argv)
