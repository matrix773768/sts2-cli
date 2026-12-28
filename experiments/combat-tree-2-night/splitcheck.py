"""Price identical successor states with and without representative fill."""
from target2 import *
def scene(tag='v11',folder='reopen',role='tune'):
    models=[0,4,8,9]
    spec=dict(role=role,groups=models,por=10,depth=1,safety=70000,hash=pin(executable(tag)),tag=tag)
    keep(folder+'/spec.json',spec)
    def worker(i,j,r):
        x=r['rank']
        with service(tag)as h:
            for t in models:
                file=f'{folder}/{x}-{t}.gz'
                if (OUT/file).exists():continue
                c=Setup(0,spec['por'],1,t,0,0,spec['safety'])
                v=quote2(h,r,c,flags=34)
                v['cfg']=asdict(c)
                save(file,v)
                if t==0 and not decode(v)['finished']:print('full incomplete',x,decode(v)['issue'])
    parallel(enumerate(rootset(role)),4,worker)
def pair(a,b,y):
    # a is the all-member calculation on the same immutable root and menu
    da,db=decode(a),decode(b)
    assert [t[:9]for t in a['F']]==[t[:9]for t in b['F']]
    u,v=da['j'],db['j']
    first=dict(exact=u,grouped=v,flip=int(u!=v),full_price=a['F'][u][-1]/1e9,grp_price=b['F'][v][-1]/1e9,
               remainder=(a['F'][v][-1]-a['F'][u][-1])/1e9,label_gain=y[v]-y[u],
               menus=da['work'],built=db['work'],saved=da['work']-db['work'],n0=da['total'],n1=db['total'])
    az=a.get('O',[]);bz=b.get('O',[])
    assert len(az)==len(bz)
    grouped=defaultdict(list)
    for t,r in zip(az,bz,strict=True):
        assert t[:2]==r[:2] and t[3:12]==r[3:12] and t[15:]==r[15:]
        assert t[13]==t[14] and r[14]==r[13] and t[2]!=-2
        if r[2]!=-2:
            assert t[14]==r[14];continue
        assert t[2]>=0 and r[11]!=r[12]
        p=t[4]/1e12
        gap=(t[14]-r[14])/1e9
        grouped[t[1]].append((p,gap,t[3]))
    action=[]
    for j,g in grouped.items():
        total=sum(p for p,_,_ in g)
        diff=sum(p*gap for p,gap,_ in g)
        mae=sum(p*abs(gap)for p,gap,_ in g)
        p,gap,k=max(g,key=lambda t:t[0]*abs(t[1]))
        assert abs((a['F'][j][-1]-b['F'][j][-1])/1e9-diff)<1e-6
        action.append(dict(index=j,picked=int(j==v),target=int(j==u),atoms=len(g),mass=total,correction=diff,
            abs_error=mae,gt2=sum(q for q,d,_ in g if abs(d)>2),max_key=k,max_p=p,max_gap=gap,max_shift=gap*p))
    return first,action
def report(src='reopen',name='REOPEN'):
    plan=get(src+'/spec.json');res=[];out=[];actions=[]
    for r in rootset(plan['role']):
        x=r['rank'];a=get(f'{src}/{x}-0.gz');d=decode(a)
        y=assess(x,a)
        for t in plan['groups'][1:]:
            b=get(f'{src}/{x}-{t}.gz')
            z=dict(rank=x,mode=t,room=r['room'],complete=d['finished']*decode(b)['finished'],full_stop=d['issue'],group_stop=decode(b)['issue'])
            if not z['complete']:
                out.append(z);continue
            first,sub=pair(a,b,y)
            out.append(z|first)
            actions.extend(z|v for v in sub)
    for room in ('Normal','Weak'):
        for t in plan['groups'][1:]:
            filt=lambda r:r['mode']==t and r['room']==room and r['complete']
            roots=list(filter(filt,out));ma=list(filter(filt,actions))
            tot=sum(r['mass']for r in ma)
            if not ma:continue
            f=dict(mode=t,room=room,eligible=len(roots),affected=len({r['rank']for r in ma}),moves=len(ma),
                flips=sum(r['flip']for r in roots),saved=1-sum(r['built']for r in roots)/sum(r['menus']for r in roots),
                replaced=sum(r['atoms']for r in ma),mass=tot/len(ma),mae_atom=sum(r['abs_error']for r in ma)/tot,
                gt2=sum(r['gt2']for r in ma)/tot,mae_move=fmean(abs(r['correction'])for r in ma),
                regret=fmean(r['remainder']for r in roots),G1_gain=fmean(r['label_gain']for r in roots))
            res.append(f);print(f)
    table(name+'.csv',res);table(name+'-CHECKS.csv',out);table(name+'-MOVES.csv',actions)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
