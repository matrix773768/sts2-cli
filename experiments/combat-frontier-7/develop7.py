"""Offline development summaries. Aggregate clocks for pilot budgeting only."""
from dash7 import *
def detail(z):
    r=observation(z)
    if z.get('control'):
        x=z['control'];t=x['tape']
        return dict(r=r,t=t,backend=x.get('backend','safe192'),drink=x['drink'])
    w=z['result']['world'];history=[]
    for l in w['search_log']:
        f=l['f6']
        a=f.get('result7',{})
        z0=f.get('offer',{})
        k=f.get('pick',0)
        history.append([l['step'],l['turn'],l['count'],k,a.get('initial',k),z0.get('kinds',['-'])[k],a.get('reason','')])
    return dict(r=r,t=w['tape'],roots=history)
def compact(label,group,arms):
    arr=defaultdict(list);times=[]
    for i,(r,b)in enumerate(panel(group)):
        for m in arms.split(','):
            p=where(label,m,r['id'])
            z=get(p)
            assert z['case']==r and z['b']==b and z['mode']==m
            a=detail(z)
            a['r'].update(enc=b['enc'],entry=b['entry'])
            arr[m].append(a)
        if i%100==0:print(i,flush=True)
    log(H/'perf'/(label+'.gz'),arr)
def load_labels(names):
    return {k:v for n in names.split(',')for k,v in get(H/'perf'/(n+'.gz')).items()}
def stats(names,control='N',segment=''):
    all=load_labels(names)
    matrix={m:[q['r']for q in a if not segment or segment in q['r']['cell']]for m,a in all.items()}
    summary(matrix,control,True)
    for m,a in matrix.items():
        print(m,[(c,sum(x['win']for x in a if c==x['cell']),sum(x['hp']-y['hp']for x,y in zip(a,matrix[control])if c==x['cell']))for c in CELLS if any(x['cell']==c for x in a)])
if __name__=='__main__':
    if sys.argv[1]=='compact':compact(*sys.argv[2:])
    else:stats(*sys.argv[1:])
