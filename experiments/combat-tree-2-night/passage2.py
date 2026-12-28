"""Event probability and reach depth. Diagnostics separate from solo elapsed time."""
from transfer2 import *
from rungs import measures,spread
EVENTS=['turn','attack','heavy','shuffle','phase']
def emit(v,head):
    d=decode(v);fs=v['F'];win=d['j'];count=len(fs)
    order=[win]+sorted([i for i in range(count)if i!=win],key=lambda i:fs[i][-1])
    assert all(fs[i][1]==i and fs[i][0]==0 for i in order)
    assert fs[win][-1]==min(q[-1]for q in fs)
    assert len(v['B2'])==len(fs)
    for i,part in zip(order,('selected','rival')):
        f=fs[i];q=measures(v,i);b=v['B2'][i]
        assert b[0]==i and b[2]>=b[3]and b[7]+b[2]>=b[8]+b[3]
        assert abs(q['paid']+q['future']-f[-1]/1e9)<1e-6
        for j,k in enumerate(EVENTS):
            q['open_'+k]=b[1+j]/1e12
            q['any_'+k]=(b[1+j]+b[6+j])/1e12
            assert 0<=q['open_'+k]<=q['any_'+k]<=1.0000001
            assert q['open_'+k]<=q[k if k!='turn'else'turns']+1e-7
        yield dict(head,side=part,j=i,best=win,n=count,prepaid=f[4],rootdraw=f[5],direct=f[8]/1e9,updated=f[-1]/1e9,
           gap=(fs[order[1]][-1]-fs[win][-1])/1e9 if len(fs)>1 else '',new=int(i>=v['V'][0][-1]),sampled=d['sampled'],
           flips=d['switches'],rollbacks=d['failed'],extra=d['aug'],**q)
def stage(workers='3',tag='v32',dst='crosscheck'):
    keep(dst+'/lock.json',dict(tag=tag,origin=pin(OUT/'transfer.json'),proof=pin(executable(tag)),tasks=pin(HOME/'passage2.py')))
    todo=iter(roots())
    def run(index):
        with service(tag)as h:
            for r in todo:
                x=r['rank'];f=f'{dst}/{x}.gz'
                if (OUT/f).exists():continue
                actual=get(f'transfer/solo/{x}-0.gz')
                rows=[];snapshots={}
                for a,c in contestants().items():
                    v=quote2(h,r,c,128)
                    d=v['D'][0];y=actual['runs'][a]['steps'][0]
                    assert d[:10]+d[16:]==y[:10]+y[16:],(x,a)
                    rows+=list(emit(v,dict(rank=x,room=r['room'],arm=a)))
                    snapshots[a]=v
                save(f,dict(rows=rows,prices=snapshots))
    with ThreadPoolExecutor(int(workers))as t:list(t.map(run,range(int(workers))))
def aggregate(rows,label):
    groups=defaultdict(list);results=[]
    for q in rows:groups[q['room'],q['arm'],q['side']].append(q)
    for (room,name,part),rs in sorted(groups.items()):
        a=dict(room=room,arm=name,side=part,n=len(rs))
        a.update(spread(rs))
        for col in ['new','flips','rollbacks','extra','direct','updated']+[f'{q}_{k}'for q in ('open','any')for k in EVENTS]:
            a[col]=fmean(x[col]for x in rs)
        results.append(a)
        if part=='selected':print(room,name,len(rs),[round(a[col],4)for col in ['D2','D3','D4','term','group','any_turn','any_heavy','any_shuffle','any_phase']])
    table(label+'.csv',results);table(label+'-DETAIL.csv',rows)
def ordinary(src='crosscheck',label='PASSAGE'):
    rows=[q for r in roots()for q in get(src+'/'+r['rank']+'.gz')['rows']]
    aggregate(rows,label)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
