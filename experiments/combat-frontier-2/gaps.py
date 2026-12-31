"""Analyze actual public decisions on the historical and ordinally sampled physical worlds."""
from a1price import *
from app_report import B,ci,np
from statistics import mean
from collections import Counter
def text(k):
    return '.'.join(op.ACT[int(v,16)]for v in ('%x'%k))
def old(i,a):
    p=W/f'pairquote-{i}-{a}.gz'
    info=read(p.with_suffix('.check'))
    q=W/f'duoreal-{i}-{a}.gz'
    assert info['sha']==digest(p) and info['parent']==digest(q)
    stream=iter(orjson.loads(gzip.open(p).read()))
    prices=op.read(op.K/f'gap/{op.cell(7 if i==7 else 19,a)}.gz')['rows']
    h={v['s']:v for v in prices if v['arm']=='P'}
    for g in orjson.loads(gzip.open(q).read()):
        s=g['master']
        for e in g['rows']:
            m=e['m']
            for idx,(off,k,st,act,paid,menu,opts) in enumerate(e['log']):
                z,mode,j,t,lo,hi,best,rs,mis=next(stream)
                assert (s,m,idx,k)==(z,mode,j,t)
                cat=''
                if m=='P':
                    u=h[s]['log'][idx];sel=u['selection']
                    if not u['complete']:cat='absent'if u['pool']=='miss'else 'unknown'
                    elif not sel:cat='untraced'
                    elif sel[1]=='opt'and u['hit']=='miss':cat='execution'
                    elif sel[1]=='miss'and sel[2]:cat='rank'
                    else:cat='other'
                yield (s,m,idx,k,st,act,paid,best,menu,opts[0],1-e['win'],rs[0],mis,rs[1],cat)
    assert next(stream,None)==None
def current(i,a):
    p=target(i,a);log=read(p.with_suffix('.ok'))
    assert digest(p)==log['sha']
    assert [digest(names(z,i,a)[1])for z in range(N)]==log['inputs']
    g=orjson.loads(gzip.open(p).read())
    maps={}
    for z in range(N):
        for s,n,r in unpack(tag('T',z,i,a)):maps[s]=r
    for s,m,idx,k,off,q,w,c,f,dead,left,miss,rc in g['rows']:
        depth,st,lo,hi,best=g['words'][q]
        menu=[]
        if m=='T':
            x=maps[s]['quotes'][idx]
            menu=[word4(y)for y in menu4(a,x)]
            assert w==menu[x['j']]
        yield (s,m,idx,k,st,w,c,best,menu,f,dead,left,miss,rc,'')
def make(i,a,source):
    ready();modes=['P','T','D21','M21']
    ymap={};extra={}
    out=[];extrema={};book=source(i,a)
    for s,m,j,k,st,w,c,best,menu,d,dead,r,mis,y,cat in book:
        if s not in ymap:ymap[s]={}
        val=ymap[s].setdefault(m,Counter())
        x=F(r[0]);z=F(y[0])
        miss=F(mis[0]) if mis else F(0)
        assert 0<=miss<=x
        val['events']+=1;val['deaths']=dead
        val['segments_wrong']+=int(x>0);val['missing']+=int(miss>0)
        val['R']+=x;val['opening']+=x*(j==0)
        val['early']+=x*(k<2);val['two_alive']+=x*int(min(st[0][1:3])>0)
        if m=='P'and cat:val['P_'+cat]+=x
        if m=='T':
            assert w in menu
            val['miss']+=miss;val['rank']+=x-miss
            gain=x-z
            val['correct']+=max(0,gain);val['damage']+=max(0,-gain)
            val['offmenu']+=max(0,gain)*int(d not in menu)
            val['clearly_new']+=max(F(),miss-z)
            val['changed']+=int(w!=d);val['changed_in']+=int(w!=d and d in menu)
        for pair in (r,mis,y):
            if pair and pair[0]!=pair[1]:
                key=(m,s,j)
                extra[key]=[pair[0],pair[1]]
        if x or (m=='T'and z):
            g,h,b,en,defend=st
            row=dict(i=i,a=a,method=m,master=s,index=j,turn=k+1,dead=dead,state='.'.join(map(str,g)),
                hand=op.hand(h),bag=op.hand(b),en=en,block=defend,act=text(w),opt=text(best),paid=c,
                alt=(text(d)if m=='T'else ''),in_menu=int(d in menu)if m=='T'else '',miss=float(miss)if m=='T'else '',
                gap=float(x),C=float(z)if m=='T'else '',gain=float(x-z)if m=='T'else '',kind=cat)
            out.append(row)
            def update(label,number):
                if number>0 and (label not in extrema or number>extrema[label][0]):
                    extrema[label]=(number,dict(example=label,**row))
            update(m,x)
            if m=='T':
                update('omission',miss);update('rank',x-miss);update('fix',x-z);update('break',z-x)
    p=W/f'{source.__name__}-events-{i}-{a}.csv'
    save(p,out)
    if extra:
        dump(p.with_suffix('.unknown'),[[list(k),v]for k,v in extra.items()])
        raise ValueError('publish interval analysis before using',i,a,len(extra))
    return ymap,[v[1]for v in extrema.values()]
def percent(y):
    low,high=ci(y[1:]);return float(y[0]),low,high
def common(i,posterior):
    plan=read(D/'LOCK-PRICE.json')['plan']
    return plan['common']+(plan['additional7']if posterior and i==7 else [])
def estimates(rows,stem):
    result=[];bymode={}
    for (group,arm),triples in rows.items():
        z=np.mean(triples,axis=0)
        bymode[(group,arm)]=z
    for (group,arm),z in bymode.items():
        rec=dict(group=group,arm=arm,n=len(rows[group,arm]))
        ref=bymode[group,'T']
        for name,col in zip(('Ra','Rb','D','absD','reduced','a_increase','b_increase'),
                (z[0],z[1],z[2],z[3],ref[3]-z[3],z[0]-ref[0],z[1]-ref[1])):
            rec[name],rec[name+'_lo'],rec[name+'_hi']=percent(col)
        result.append(rec)
        if group==0:print(group,arm,*(round(rec[k],4)for k in ('Ra','Rb','D','absD','reduced','reduced_lo','reduced_hi')))
    save(D/f'{stem}-BUILD.csv',result)
def compute(posterior=False):
    ready()
    glob=cells if posterior else grid4
    source=current if posterior else old
    stem='NEW'if posterior else 'REACH'
    scores={};grouped=collections.defaultdict(list);matches=[];details=[];ex=[];records=[]
    fields='deaths events segments_wrong missing R opening early two_alive miss rank correct damage offmenu clearly_new changed changed_in P_rank P_unknown P_absent P_execution P_untraced P_other'.split()
    for i in (7,8):
        ids=None;prices={}
        for j,a in glob:
            if i!=j:continue
            worlds,errs=make(i,a,source);ex+=errs
            if ids is None:
                ids=sorted(worlds);n=len(ids);assert n==(N*span if posterior else (40 if i==7 else 36))
                rng=np.random.default_rng(979164+i)
                boot=rng.multinomial(n,np.ones(n)/n,size=B)/n
                boot=np.concatenate([np.full((1,n),1/n),boot])
            assert ids==sorted(worlds)
            prices[a]=float(ref(i,a))
            for m in experiments:
                v=np.array([[float(worlds[s][m][f])for f in fields]for s in ids])
                for s,item in zip(ids,v):records.append(dict(i=i,a=a,method=m,master=s,**dict(zip(fields,item))))
                loss=boot@v[:,fields.index('R')]
                scores[i,a,m]=loss
                _,lo,hi=percent(loss)
                typ=dict(i=i,a=a,arm=m,n=len(ids),V=prices[a],lo=lo,hi=hi,**dict(zip(fields,np.mean(v,axis=0))))
                if m=='T':assert abs(typ['R']-typ['miss']-typ['rank'])<1e-8
                if not posterior and m=='P':
                    assert abs(typ['R']-sum(typ[k]for k in fields if k.startswith('P_')))<1e-8
                details.append(typ)
        for h,a,b in common(i,posterior):
            opt=prices[b]-prices[a]
            for m in experiments:
                x,y,k=[scores[i,u,m]for u in (a,b,h)]
                bias=x-y
                for t in (i,0):grouped[t,m].append(np.stack((x,y,bias,abs(bias))))
                rec=dict(i=i,base=h,a=a,b=b,arm=m,opt=opt,flip=int(opt*(opt-bias[0])<0))
                for name,r in zip(('D','margin','skip_a','skip_b'),(bias,opt-bias,prices[h]-prices[a]+k-x,prices[h]-prices[b]+k-y)):
                    rec[name],rec[name+'_lo'],rec[name+'_hi']=percent(r)
                matches.append(rec)
    save(W/f'{stem}-worlds.csv',records)
    save(D/f'{stem}-ACTION.csv',details);save(D/f'{stem}-EXTREME.csv',ex);save(D/f'{stem}-MATCH.csv',matches)
    estimates(grouped,stem)
    result=[]
    for g in [0,7,8]:
        for m in experiments:
            r=[x for x in details if x['arm']==m and g in (0,x['i'])]
            z=np.mean([scores[x['i'],x['a'],m]for x in r],axis=0)
            point,lo,hi=percent(z)
            d=np.mean([scores[x['i'],x['a'],'T']-scores[x['i'],x['a'],m]for x in r],axis=0)
            diff,l,h=percent(d)
            rec=dict(group=g,arm=m,n=len(r),R_lo=lo,R_hi=hi,T_minus_arm=diff,lower=l,upper=h,
                **{f:mean(t[f]for t in r)for f in fields})
            assert abs(rec['R']-point)<1e-9
            if g==0:print(m,*(round(rec[t],6)for t in ('R','T_minus_arm','lower','upper','miss','rank','correct','damage','offmenu','clearly_new')))
            result.append(rec)
    save(D/f'{stem}-SUMMARY.csv',result)
if __name__=='__main__':compute('new'in sys.argv)
