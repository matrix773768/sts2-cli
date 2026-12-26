"""Independent cost recurrence with sparse caching at chance boundaries."""
from grid5 import *
def evaluate(f,t,op=1,cap=1550000,limit=390000000,ver=None):
    g=Game(f);s=g.start if op else g.init
    r,b,c=g.units(t)
    base=(b*c**r)**t*b**op
    n=next((d for d in [8,16,32]if (base*10**6).bit_length()<d*64),None)
    if max(b,c)>=1<<128 or n is None:return dict(stop='width')
    m=Machine(ver or 'floor'+str(n))
    n=m.meta['limbs']
    if (base*10**6).bit_length()>=n*64:m.close();return dict(stop='width')
    before=stamp(m)
    out=m.call(g,'floor',s,t,r,b,c,limit,cap,op)
    after=stamp(m);m.close()
    row=dict(at=now(),width=n,cap=cap,limit=limit,cpu=after[1]-before[1],wall=after[0]-before[0],peak=after[2],code=m.meta['src'])
    if out[0]=='stop':return dict(row,stop=out[1])
    z,d,keys,visits,edges,ns=out
    assert int(d,16)==base
    return dict(row,value=str(Fraction(int(z,16),base)),keys=int(keys),visits=int(visits),edges=int(edges),ns=int(ns))
def reference(p,v):
    if v['tag']=='back1':
        lab=Probe()
        i,a=map(int,v['rank'].split('-'));s=next(masters('development'))
        f=lab.start(seed(s,i,a));lab.close()
    elif v['tag'].startswith('c'):f=real(v['rank'])
    else:f=read(J/f"grid/native/{v['rank']}.gz")['frame']
    assert sha(raw(f))==v['public']
    return f
def one(p,name='r1',cap=1550000,limit=390000000):
    dst=J/'ceilings'/name/p.parent.parent.name/(p.parent.name+'.json')
    if dst.exists():return
    v=read(p);x=v['primary']
    if 'lo'not in x:return
    f=reference(p,v);q=evaluate(f,v['depth'],v['opening'],cap,limit,v['ver']if v['tag'].startswith('c')and v['tag']not in ('c1','c2','c3a')else None)
    if 'value'in q:
        assert x['lo']==q['value']
        result='lower'
        if 'value'in v.get('high',{}):
            assert x['up']==v['high']['value']
            assert hashfile(p.parent/'upper.txt')==v['witness']
            result='equal'if x['up']==q['value']else 'interval'
    else:result=q['stop']
    store(dst,dict(other=q,rank=v['rank'],tag=v['tag'],status=result,original=hashfile(p),depth=v['depth']))
    print(p.parent.name,result,q.get('keys'),q.get('peak',0)//1000000,now(),flush=True)
def main(specs):
    for group in specs:
        for p in sorted((J/'cert'/group).glob('*/checked.json')):
            v=read(p)
            if left()<3100 or ram()[1]<6e9:break
            if v['status']=='equal'and group=='batch1'and v['rank']not in ['alone-Base','draw-Base']:continue
            one(p)
if __name__=='__main__':main(sys.argv[1:])
