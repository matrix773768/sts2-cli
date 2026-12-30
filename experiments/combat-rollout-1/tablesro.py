"""Read only receipts. Never generate or rank a gameplay candidate here."""
from reviewro import *
from statistics import mean
import numpy as np
from collections import defaultdict
def fmt(x):return round(float(x),6)
def sign(x):return (x>0)-(x<0)
def stderr(x):return statistics.stdev(x)/math.sqrt(len(x))if len(x)>1 else 0.
def groups(rows,keys):
    all_=defaultdict(list)
    for x in rows:all_[tuple(x[k]for k in keys)].append(x)
    return list(all_.items())
def percentile(v,p=95):return fmt(np.percentile(v,p))
def interval(rows,metric):
    d=defaultdict(list)
    for z in rows:d[z['donor']].append(z[metric])
    h=sorted(d);k=len(h)
    count=np.array([len(d[t])for t in h],dtype=np.float64)
    sums=np.array([sum(d[t])for t in h],dtype=np.float64)
    draws=np.random.default_rng(82490).integers(0,k,(8192,k))
    bs=sums[draws].sum(axis=1)/count[draws].sum(axis=1)
    return dict(n=len(rows),donors=k,avg=fmt(sums.sum()/count.sum()),equal=fmt((sums/count).mean()),
                low=percentile(bs,2.5),high=percentile(bs,97.5))
def judge(label,n):
    v=get(f'judge/{label}/book.json');out={}
    assert len(set(z['serial']for z in v['rows']))==len(v['rows'])
    for index,e in enumerate(v['rows']):
        key=e['r']['key']
        assert e['serial']==(0xdf<<56)+(v['domain']<<44)+(index<<28)
        full=[];ids=e['ids']
        for f in sorted((OUT/'judge'/label).glob(key+'-*.gz')):
            s=read(f)
            assert s['ids']==ids and s['menu']==e['menu']and not s['roll']
            assert s['start']==e['serial']+(len(full)<<12)
            assert all(len(z)==len(ids)for z in s['runs'])
            full.extend(s['runs'])
        assert len(full)==n,(key,len(full),n)
        out[key]={j:list(col)for j,col in zip(ids,zip(*full),strict=True)}
    return out
def rawdiff(a,b):
    assert len(a)==len(b)
    if any(x[0]is None for x in a+b):return None
    return [util(y[0])-util(x[0])for x,y in zip(a,b)]
def pairs_table(label,group,n):
    book=judge(group,n)
    result=[]
    for r in roots(group):
        key=r['key'];q=get('pair/'+label+'/'+key+'.gz')
        ids=q['ids'];assert len(ids)==2
        b=book[key]
        d=rawdiff(b[ids[0]],b[ids[1]])
        assert d is not None
        old=mean(d);peer=q['samples'][0]
        for m,t in zip(['mu','F','G','oneG'],q['samples'],strict=True):
            assert t['paths']==peer['paths'] and t['slots']==ids and t['base']==peer['base'] and t['loaded']==1
            a,z=[list(col)for col in zip(*t['runs'])]
            e=rawdiff(a,z)
            flat=a+z;j=len(a)
            assert e is not None
            du=mean(e)
            cost=lambda f:f[1]+128*int(f[0]==0)
            c=mean(cost(x)-cost(y)for x,y in zip(a,z))
            cnt=lambda t:sum(x[8][t]for x in flat)
            result.append(dict(key=key,cell=r['cell'],donor=r['donor'],stage='mid'if r['idx']else 'open',label=label,
                method=m,left=ids[0],right=ids[1],n=j,b7n=n,failed=sum(x[0]is None for x in flat),
                wins=sum(x[0]>0 for x in flat),Utotal=sum(util(x[0])for x in flat),paid=sum(x[1]for x in flat),
                potions=sum(x[5]for x in flat),mutual=sum(x[0]==y[0]==0 for x,y in zip(a,z)),
                same_hp=sum(x[0]==y[0]for x,y in zip(a,z)),diff=fmt(du),se=fmt(stderr(e)),b7=fmt(old),b7se=fmt(stderr(d)),
                b7plus=sum(x>0 for x in d),b7minus=sum(x<0 for x in d),vote=ids[int(du>0)],
                gain=fmt(old*int(du>0)),error=fmt(abs(old)*int((du>0)!=(old>0))),support=int(old*du>0),
                direction=int(bool(old*du)),tie=int(du==0),flip=fmt(c),unit_change=int((c>0)!=(du>0)),
                menus=cnt(0),width=cnt(1),single=cnt(2),represented=cnt(3),rank=cnt(4),changed=cnt(5),
                net=cnt(6),net_ms=fmt(cnt(7)/1e6),edges=cnt(8),dedup=cnt(9),caps=cnt(10),calls=cnt(12),
                steps=cnt(13),menu_ms=fmt(cnt(14)/1e6),decisions=cnt(15),path_ms=fmt(sum(x[7]for x in flat)/1e6),
                ms=fmt(t['wall']/1e6)))
    return result
def pair_summary(all_):
    out=[]
    for (lab,m),rows in groups(all_,['label','method']):
        sm=lambda k:sum(t[k]for t in rows)
        k=2*sm('n')
        out.append(dict(label=lab,method=m,roots=len(rows),paths=k,win=sm('wins'),u=fmt(sm('Utotal')/k),
              switches=sum(v['diff']>0 for v in rows),net_gain=fmt(sm('gain')/len(rows)),mistake=fmt(sm('error')/len(rows)),
              good=sum(v['gain']>0 for v in rows),bad=sum(v['gain']<0 for v in rows),support=sm('support'),
              direction=sm('direction'),ties=sm('tie'),both_dead=sm('mutual'),unit_change=sm('unit_change'),
              path_ms=fmt(sm('path_ms')/k),batch_ms=fmt(sm('ms')/len(rows)),net_ms=fmt(sm('net_ms')/k),
              menu_ms=fmt(sm('menu_ms')/k),menus=sm('menus'),single=sm('single'),represented=sm('represented'),
              width=sm('width'),rank=sm('rank'),changed=sm('changed'),caps=sm('caps'),dedup=sm('dedup')))
    return out
def timing(label):
    z=[]
    for f in sorted((OUT/'path'/label).glob('*.gz')):
        x=read(f);r=x['r'];ref=x['runs']['rank0']['s']['j']
        for name,y in x['runs'].items():
            s=y['s'];d=s.get('detail',{});ro=s['ro']
            early=d.get('early',[]);book=d.get('book',[])
            col=lambda t:sum(pair[t]for q in d.get('trigger',[])for pair in [q])
            proposal=d.get('ids',[])
            z.append(dict(label=label,key=r['key'],cell=r['cell'],donor=r['donor'],method=name,j=s['j'],other=ref,
                initial=d.get('initial',s['risk'][0][0] if s['risk']else s['j']),
                first=proposal[0]if proposal else '',second=proposal[1]if proposal else '',at=d.get('at',0),
                arms=len(s['menu']),passes=len(early),final=len(book),fights=len(early)*len(s['menu'])+len(book)*2,
                attempts=col(0),legal=col(1),changes=col(2),local=ro[16],child=ro[17],localms=fmt(ro[18]/1e6),
                net=ro[6],ms=fmt(y['wall']/1e6),core=fmt(y['ns']/1e6),gaps=d.get('bad',0)))
    return z
def by_clock(records):
    for (label,name),t in groups(records,['label','method']):
        print(label,name,len(t),*(round(mean(x[k]for x in t),2)for k in ['ms','core','attempts','changes','localms']),
              sum(x['at']==2 for x in t),sum(x['j']!=x['other']for x in t),sum(x['gaps']for x in t))
if __name__=='__main__':
    for name in sys.argv[1:]:by_clock(timing(name))
