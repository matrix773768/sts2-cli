"""Measures, with all losses and no-op rows retained."""
from resourceenv import *
from collections import defaultdict
from statistics import mean,median
from fractions import Fraction
import math,random
def U(x):return x+46*(x>0)
def contrasts(row):
    a,b,c,d=row
    return dict(early=b-a,late=c-a,G=d-a,extra=d-b,over_late=d-c,I=d-b-c+a)
def average(rows):
    return [mean(x)for x in zip(*rows,strict=True)]
def units(rows,field):
    v=defaultdict(list)
    for row in rows:v[row['donor']].append(row[field])
    return [mean(v[k])for k in sorted(v)]
def ci(a):
    if not a:return {}
    a=list(map(float,a));x=mean(a);n=len(a)
    if n>1:
        rnd=random.Random(342731)
        v=sorted(sum(rnd.choices(a,k=n))/n for _ in range(8192))if len(set(a))>1 else [x]*8192
        lo,hi=v[204],v[7987]
        drop=[(sum(a)-y)/(n-1)for y in a]
    else:lo=hi=x;drop=[x]
    return dict(n=n,avg=x,win=sum(y>0 for y in a),loss=sum(y<0 for y in a),tie=a.count(0.),low=lo,high=hi,
                min_drop=min(drop),max_drop=max(drop))
def costs(x):return dict(mean=mean(x),p95=sorted(x)[math.ceil(.95*len(x))-1],maximum=max(x))
def panel(tag,writeit=False,partial=False):
    variants=get(f'prestudy-{tag}.json')['config']
    data=[];cases=defaultdict(list)
    for item in get(f'prestudy-{tag}.json')['rows']:
        r=item['r']
        if partial and not (OUT/f"study/{tag}/{r['id']}.gz").exists():continue
        d,h=[get(f"{k}/{tag}/{r['id']}.gz")['head']for k in ['mechanism','study']]
        for i,name in enumerate(variants):
            z=d['resource']['rows'][i]
            marks=z.get('discovery',{})
            if not marks:
                assert z['state']=='empty'
                base=[0]*4;before=ctr=base;bad=alt=offer=False;sel=confirm=ns=hits=ex=dup=count=free=score=0
                names=['',''];diff=0;turn=-1;immediate=0;single=0
            else:
                pack=marks['package'];offer=True;b,a=pack['b'],pack['a']
                diff=mean(U(x)-U(y)for x,y in zip(d['grid'][b],d['grid'][a]))
                alt=bool(d['challenger']);bad=diff<=0
                assert len(z['replay']['rows'])==10
                before=average([[U(hp)for hp in t[1]]for t in z['replay']['rows']])
                assert abs(before[1]-before[0]-diff)<1.e-9
                if 'confirm'in z:
                    confirm=z['confirm']['checks'][0][0] if z['confirm']['checks']else 0
                else:confirm=0
                selected=marks['choices'][marks['pick']]
                first=selected['marks'][0][1];turn=first['turn']-z['turn'];free=first['free']
                count=len(selected['marks'])
                single=U(selected['cols'][0][2][-1])-U(selected['cols'][0][2][0])
                score=marks['score'];ns=z['ns'];names=[marks['action_a'],marks['action_b']]
                immediate=int(pack['aa'][0]!=pack['bb'][0])
            grid=h['resource']['rows'][i]['grid']
            assert len(grid)==16,(r['id'],name,len(grid))
            values=average([[U(x[0])for x in col]for col in grid])
            v=contrasts(values);sel=z['state']=='buy'
            hits=sum(col[3][1]>0 for col in grid)
            ex=sum(col[3][1]==2 for col in grid)
            gain=contrasts(before)
            data.append(dict(id=r['id'],donor=r['i'],room=r['cell'],method=name,offer=int(offer),
                no_challenger=int(not d['challenger']),lost=int(bad),buy=int(sel),diff=diff,
                lead=immediate,turn=turn,between=free,uses=count,score=score,first=single,discovery=gain['G'],
                confirm=confirm,hits=hits,second=ex,**v,shift=v['G']-gain['G'],policy=v['G']if sel else 0,
                complementary=int(v['early']<0 and v['late']<0 and v['G']>0),ms=ns/1e6,old=names[0],new=names[1]))
    summary={}
    for name in variants:
        t=[x for x in data if x['method']==name]
        if not t:continue
        vals={k:ci(units(t,k))for k in ('first','G','extra','I','policy','discovery','shift','confirm')}
        counts={k:sum(x[k]for x in t)for k in ('offer','buy','lost','no_challenger','lead','hits','second','complementary')}
        summary[name]=dict(n=len(t),**counts,values=vals,ms=mean(x['ms']for x in t))
        print(name,len(t),counts['buy'],counts['lost'],counts['hits'],counts['second'],counts['complementary'],
              [round(vals[k]['avg'],2)for k in ['first','discovery','confirm','G','extra','I','policy']],round(summary[name]['ms'],1))
    if writeit:
        assert len(data)==34*len(variants)
        export('DEVELOPMENT.csv'if tag=='r2'else'REVISED.csv',data)
        save('mechanism.json'if tag=='r2'else'revised.json',summary)
    return data
if __name__=='__main__':panel(sys.argv[1]if len(sys.argv)>1 else'r2',True)
