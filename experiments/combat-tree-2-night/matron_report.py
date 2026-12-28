"""Independent arithmetic / aggregation checks on exported single-case evidence."""
from tnenv import *
from fractions import Fraction
from math import prod
def fields(lines,kind):
    return [list(map(int,x.split()[len(kind.split()):]))for x in lines if x.startswith(kind+' ')]
def path(n):
    a=[]
    while n:
        k=n%256-1
        assert k==0 or k in (1,5,9,17,21,25,29,33)
        a.append(str(k));n//=256
    assert 1<=len(a)<=6
    return ' '.join(a)
def roots():
    a=get('ml5/both22.gz')['rows']
    b=get('mat2a/out.json')['lines']
    assert get('mat2a/out.json')['code']==digest(OUT/'mat2a/second.rs')
    assert (HOME/'src/matron_alt.rs').read_text('utf8')==(OUT/'mat2a/second.rs').read_text('utf8')
    def frozen(x):
        return [line.rsplit(' ',1)[0] if line.startswith(('L ','T '))else ' '.join(line.split()[:-2]) if line.startswith('V ')else line for line in x]
    assert frozen(a)==frozen(get('ml3/both22.gz')['rows'])
    q=get('ml5/oracle22.gz')['rows']
    assert frozen(q)==frozen(get('ml4/oracle22.gz')['rows'])
    r=fields(a,'T');s=fields(b,'T')
    assert len(r)==len(s)==12
    for x,y,prior in zip(r,s,[1]+[v[2]for v in r[:-1]]):
        assert [x[0],x[1],prior,x[4],x[9]]==y[:-1]
    assert r[-1][2:5]==[0,0,0]
    law=[v[1]for v in r];scale=prod(law)
    assert law==[1,792,21,364,462,6,1365,462,6,1365,462,6]
    assert scale*188<2**128
    roots=[];opt={}
    for i,name in enumerate(['false','true']):
        (v,),(v2,)=(fields(z,'V '+name)for z in [a,b])
        assert v[:3]==v2[:3] and v[0]==scale
        # The second reader keeps actions with higher pay for the same
        # successor. Equal outcome values do not imply equal cache sizes.
        (v3,)=fields(get('mat2p/out.json')['lines'],'V '+name)
        assert v3[:3]==v2[:3] and v2[3]>=v3[3]==sum(fields(a,'M '+name)[0])>0
        mode=['win','cost'][i]
        scores=fields(a,'ROOT')[i*4:i*4+4]
        assert len(scores)==4
        for k,d,c,den,w,h in scores:
            assert den==scale
            roots.append(dict(target=mode,path=path(k),damage=d,paid=c,w=w,r=h,den=den,win=w/den,
                hp_if_survive=h/w,expected_paid=60-h/den,expected_cost=188-(128*w+h)/den,optimal=int([w,h]==v[1:3])))
        values=[(w,h)for _,_,_,_,w,h in scores]
        assert max(values,key=lambda y:((128*y[0]+y[1]if i else y[0]),y))==tuple(v[1:3])
        opt[mode]=v[1:3]
    assert opt['win'][0]>=opt['cost'][0]and 128*(opt['win'][0]-opt['cost'][0])<=opt['cost'][1]-opt['win'][1]
    assert fields(q,'FINAL')==[[scale,*opt['win']]]
    return scale,opt,roots,law,q
def check(arms):
    d,opt,root,law,q=roots();best,life=opt['win']
    turns=[];sums=[];examples=[];wins=[]
    for arm,prefix in [('Oracle','')]+arms:
        if prefix:
            info=get(f'{prefix}/{arm}/plan.json')
            if arm=='Long':
                assert info['cfg']==get(f'{prefix}/method.json')['cfg']
                assert info['cfg']==dict(get('mat-pass/Press/plan.json')['cfg'],fuel=108000,depth=7)
            else:assert info['cfg']==get(f'south/59_7-{arm}.gz')['cfg']
            rows=get(f'{prefix}/{arm}/receipt.json')
        else:rows=q
        cuts={x[0]:x[1:]for x in fields(rows,'CLIP')}
        recs=fields(rows,'F')
        before=best;prev=1;prefix_mass=0;gain=0;asked=0;skipped=0;cap=0;known=0
        assert len(recs)<=12
        for i,(j,n,k,count,agree,out,nextn,old,cur,now,total,rem,hp,worst)in enumerate(recs):
            assert j==i+1 and old==before and prev==n
            take=sum(a[2]for a in fields(rows,'A')if a[0]==j)
            heal=sum(a[2]*a[1]for a in fields(rows,'A')if a[0]==j)
            assert now==take and total==prefix_mass+now and rem>=hp==gain+heal
            miss,unresolved,upper,ru=cuts.get(j,[0]*4)
            assert cap<=upper<=unresolved<=d-total and unresolved>=skipped
            assert total+upper<=cur<=old<=best and worst<=old-cur
            assert 0<=agree+out+miss<=count<=k and ru<=60*upper
            if arm=='Oracle':assert agree==count and rem==life and old==cur==best
            for t,h,m in fields(rows,'A'):
                if t==j:
                    assert 1<=h<=60 and m>0 and m%prod(law[j:])==0
                    wins.append(dict(arm=arm,turn=t,health=h,w=m,den=d,p=m/d))
            g=[g for g in fields(rows,'G')if g[0]==j]
            assert len(g)==int(worst>0)
            for _,reach,x,y,a,z,h,p,num,*s in g:
                assert len(s)==387 and s[123]==h and s[3]==p
                assert reach*(x-y)==worst and reach%num==0
                den=prod(law[j:])
                assert 0<=y<x<=den
                examples.append(dict(arm=arm,turn=j,hp=h,foe=p,hand=' '.join(str(k)for k in range(9)for _ in range((s[0]>>(k*8))&255)),
                  reach=reach/prod(law[:j]),oracle=path(a),actual=path(z),best=x/den,after=y/den,
                  loss=worst/d,share=worst/best,state=sha(raw(s))))
            calls=count-miss;asked+=calls
            if prefix:
                z=get(f'{prefix}/{arm}/a{j}.gz')
                assert len(z['rows'])==count and sum(row is not None for row in z['rows'])==calls
                assert get(f'{prefix}/{arm}/f{j}.json')=='F '+' '.join(map(str,recs[i]))
                assert all(row is None or row[0]>0 for row in z['rows'])
                known+=(calls+498)//499
            turns.append(dict(arm=arm,t=j,states=n,hands=k,winnable=count,queried=calls,optimal=agree,lose_all=out,suspended=miss,
                after_states=nextn,win_now=now,win_done=total,done_hp=hp,possible=cur,opening_den=d,possible_p=cur/d,secured_p=total/d,
                remain_fraction=cur/best,lost_fraction=(old-cur)/best,largest=worst/d,unresolved_p=unresolved/d,width_p=upper/d,
                upper_w=upper,unresolved=unresolved))
            before,prev,prefix_mass,gain,skipped,cap=cur,nextn,total,hp,unresolved,upper
        assert not prev and before==prefix_mass+cap and fields(rows,'FINAL')==[[d,prefix_mass,gain]]
        sums.append(dict(arm=arm,store=prefix,queries=asked,resume_sample=known,den=d,w=prefix_mass,r=gain,
           open_w=cap,open_p=skipped/d,lower=prefix_mass/d,upper=before/d,ratio_lo=prefix_mass/best,ratio_hi=before/best,
           paid_lo=60-(gain+60*cap)/d,paid_hi=60-gain/d,
           cost_lo=188-(128*prefix_mass+gain+188*cap)/d,cost_hi=188-(128*prefix_mass+gain)/d))
        print(arm,asked,prefix_mass,gain,cap,prefix_mass/d,before/d,prefix_mass/best,before/best)
    return dict(FIRST=root,STEP=turns,SUM=sums,GAP=examples,END=wins)
def main(mode='peek',args='mat-pass/Leaf'):
    arms=[(k,p)for p,k in [z.split('/')for z in args.split(',')]]
    out=check(arms)
    if mode=='table':
        for k,v in out.items():table('MATRON-'+k+'.csv',v)
    elif mode=='verify':
        for k,v in out.items():
            rows=list(csv.DictReader((DOC/f'MATRON-{k}.csv').open(encoding='utf8')))
            assert rows==[{a:str(b)for a,b in x.items()}for x in v]
if __name__=='__main__':main(*sys.argv[1:])
