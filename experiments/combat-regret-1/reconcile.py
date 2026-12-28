"""Second computation from H/A/T, candidate and root records only. No import of the reporting engine."""
from lab import *
import itertools
from statistics import fmean
def equal(t,v):
    if v==INF:assert t==''
    else:assert abs(float(t)-v)<1e-10,(v,t)
def bootstrap(data,row):
    assert len(data)==128
    source=random.Random(62025)
    vals=sorted(fmean(source.choices(data,k=128))for _ in range(10000))
    equal(row['low'],vals[249]);equal(row['high'],vals[9749]);equal(row['mean'],fmean(data))
    idx=max(range(128),key=lambda k:abs(data[k]))
    assert int(row['peak'])==idx
    equal(row['drop'],fmean(data[:idx]+data[idx+1:]))
def audit_values(j,m,r):
    # Work on extended real values and convert to the sentinel only at serialization.
    high=lambda a:math.inf if a==INF else a
    pos=lambda a,b:max(0,a-b)
    base=r[3];opt=min(high(r[4]),*(high(k[6])for k in m))
    vals=[max(base,v[5])for v in m]
    caps=list(map(high,[v[6]for v in m]))
    lo,hi=min(vals),min(caps)
    direct=max(max(v[7]for v in m),vals[j]-hi)
    gap=max(0,lo-opt)
    dir_cap=min(max(high(v[8])for v in m),caps[j]-lo)
    gap_cap=hi-base
    low=max(direct+gap,vals[j]-opt)
    up=min(dir_cap+gap_cap,caps[j]-base)
    dir_cap=min(dir_cap,up-gap)
    gap_cap=min(gap_cap,up-direct)
    direct=max(direct,low-gap_cap)
    gap=max(gap,low-dir_cap)
    assert direct+gap<=low<=up<=dir_cap+gap_cap
    return {k:INF if v==math.inf else v for k,v in dict(L=base,U=opt,ML=lo,MH=hi,B=vals[j],H=caps[j],
        reg=low,cap=up,sl=direct,su=dir_cap,gl=gap,gu=gap_cap).items()}
def main():
    pins();z=get('lock.json');start=get('start.json')
    assert digest(OUT/'start.json')==z['launch']
    pop=rows('panel');cases=get('readout/points.gz');seen={};cache={};cnt=Counter();masters=defaultdict(list)
    fields=tab('BOUTS.csv');pos=0;summary=defaultdict(Counter);incorrect=set()
    for ix in range(512):
        inp=OUT/f'inputs/panel/{ix}.gz'
        assert digest(inp)==z['inputs'][ix]
        it=get(inp);v=it['v'];i=ix%128;r=pop[i]
        assert start['grid'][ix]==[i,ix//128,it['key'],r['entry'],r['master']]
        assert it['key']==number('regret1','frozen-E58',r['entry'],ix//128) and it['j']==ix
        cursor=0;turn=1;paid=v['B'][0][0];left=paid;num=Counter();stop=None;resolved=0
        assert v['B'][0][1]and len(v['H'])==len(v['T']) and len(v['H'])>0
        for h,(line,tr)in enumerate(zip(v['H'],v['T'])):
            name,pick,n,ini,w,l,bill,_,_,_,advance,_,_,*s=line
            assert name==h and tr[1:4]==[w,l,bill] and len(s)==387
            menu=v['A'][cursor:cursor+n];cursor+=n
            assert menu[pick][19:21]==[w,l] and menu[pick][9]<=min(e[9]for e in menu)+1
            sig=sha(raw((it['entry'],s)));row=cases[pos];pos+=1
            assert row['s']==sig and row['h']==h and row['ix']==ix and turn==row['turn']and row['left']==left
            if sig not in seen:
                assert z['tasks'][sig]==dict(ix=ix,h=h,i=i)
                seen[sig]=[];v0=get('main/'+sig+'.gz')
                if ix<128:
                    v1=get('more/'+sig+'.gz')
                    assert v0['RC']==v1['RC'][:4*n]
                    assert all(u[:22]==v2[:22]for u,v2 in zip(v0['RS'],v1['RS']))
                    cnt['extended']+=1
                else:v1=v0
                cache[sig]=v1
                assert len(v1['RS'])==(6 if ix<128 else 4)
            seen[sig].append([ix,h]);sample=cache[sig]
            for layer in range(6):
                k=min(layer,len(sample['RS'])-1);root=sample['RS'][k]
                assert root[:3]==[k,*z['extended'][k]]
                m=sample['RC'][k*n:k*n+n]
                assert len(m)==n and m[pick][2]==bill*Q and m[pick][7:10]==[0,0,1000000]
                for j,e in enumerate(m):
                    assert e[:2]==[k,j]and e[2]<=e[5]<=e[6]and 0<=e[7]<=e[8]and 0<=e[9]<=1000000
                    if k:
                        earlier=sample['RC'][(k-1)*n+j]
                        assert earlier[5]<=e[5]<=e[6]<=earlier[6] and earlier[2:5]==e[2:5]
                values=audit_values(pick,m,root)
                for tag,keep in [('all',True),('entry',h==0),('unique',len(seen[sig])==1),('key0',ix<128)]:
                    if keep:summary[tag,layer].update(n=1,reg=values['reg'],l=values['L'],closed=values['L']==values['U'],
                        cert=values['cap']==0,mistake=values['reg']>0,near=values['cap']*10<=Q)
            assert all(row[t]==v2 for t,v2 in values.items())
            assert row['level']==root[1]and row['pick']==pick
            if values['reg']:incorrect.add((ix,h))
            if h==0:entry=values['L']
            if stop is None:
                if values['cap']*10>Q:stop=left*Q-values['L']
                else:resolved+=values['cap']
            turn+=advance;left-=bill
            cnt.update(decisions=1,candidates=n,unpriced=sum(e[3]==0 for e in m),single=n==1,paid=bill)
            num.update(lower=values['reg'],omission=values['gl'],selection=values['sl'])
        assert not left and len(v['A'])==cursor and ix==int(fields[ix]['ix'])
        num.update(actual=paid*Q,entry_L=entry,entry_upper=paid*Q-entry,stopped_upper=resolved+(stop or 0))
        for name,y in num.items():equal(fields[ix][name],y/Q)
        masters[i].append(num)
    assert len(seen)==2029 and z['usage']==seen and pos==len(cases)==2506
    assert incorrect=={(int(y['ix']),int(y['h']))for y in tab('ERRORS.csv')}
    cnt.update(games=512,worlds=len(masters),errors=len(incorrect),unique=len(seen))
    for key,t in get('inputs/panel-0-4.json').items():
        if key!='disagree':assert t==cnt[key]
    for u in tab('TIERS.csv'):
        d=summary[u['group'],[v[0]for v in z['extended']].index(int(u['level']))]
        for field in ('n','closed','cert','near','mistake'):assert d[field]==int(u[field])
        equal(u['lower'],d['l']/Q);equal(u['regret'],d['reg']/Q)
    for u in tab('INTERVALS.csv'):
        metric=u['metric']
        bootstrap([sum(y[metric]for y in masters[i])/(4*Q)for i in range(128)],u)
    assert cnt['extended']==644
    print(cnt);save('qa/numeric.json',dict(counts=cnt,lock=digest(OUT/'lock.json'),points=digest(OUT/'readout/points.gz')))
if __name__=='__main__':main()
