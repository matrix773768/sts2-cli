"""Read the released development corpus; enforce environment identities and immutable products."""
from lab import *
from api import *
def check():
    h=fh('plan.json');assert h==Path('plan.sha256').read_text().split()[0]
    p=js('plan.json')
    for name,m in p['files'].items():assert fh(name)==m,name
    for name,m in js('visible.json')['files'].items():assert fh(D/('visible/'+name+'.gz'))==m
    assert protected()==js('base.json')['base']
    return p
def visible(name):
    assert name in ('training','development','roots')
    k=D/('visible/'+name+'.gz')
    assert fh(k)==js('visible.json')['files'][name]
    return unpack(k)
def training():
    return [(j,Question(*q),w[3],tuple(c))for j,q,w,y,c in visible('training')]
def batched(gen,items,b=512):
    out=[]
    for i in range(0,len(items),b):
        q,s=zip(*items[i:i+b]);out.extend(gen(q,s))
    assert len(out)==len(items)
    return [tuple(map(int,c)) for c in out]
def predict(gen,items,b=512):
    """Read only public question first. Branch continuation receives a bit only after valid LOOK."""
    qs=sorted(set(q for q,_ in items))
    head=dict(zip(qs,batched(gen,[(q,2) for q in qs],b)))
    sens=sorted({(q,s) for q,s in items if head[q][:1]==(LOOK,)})
    more=dict(zip(sens,batched(gen,sens,b)))
    assert all(z[:1]==(LOOK,) for z in more.values())
    return [more.get((q,s),head[q]) for q,s in items],(len(qs),len(sens))
def pool_rows(dev,sub=False):
    x=[]
    for k,v in sorted(dev['panel'].items()):
        for i,(q,w,y) in enumerate(v):
            if not sub or i<sub:x.append((k,i,Question(*q),w,y))
    return x
def measure(rows,codes,block=None):
    from cpu import run
    assert len(rows)==len(codes)
    return [[k,i,*run(c,w,block=block)] for (k,i,q,w,y),c in zip(rows,codes)]
def summarize(rows,out):
    counts=defaultdict(list)
    for row,v in zip(rows,out):
        assert tuple(row[:2])==tuple(v[:2])
        counts[row[0]].append(float(v[3]==0 and row[4]==v[2]))
    macro=defaultdict(list)
    for k,u in counts.items():
        macro[k.split('|')[0]].append(sum(u)/len(u))
        if not k.endswith('seen'):macro['core'].append(sum(u)/len(u))
    return {k:round(100*sum(v)/len(v),4) for k,v in macro.items()}
def dev_score(gen,rows):
    t=time.perf_counter()
    codes,actual=predict(gen,[(q,w[3])for k,i,q,w,y in rows])
    out=measure(rows,codes)
    return dict(summary=summarize(rows,out),seconds=time.perf_counter()-t,physical=actual,actions=codes,results=out)
