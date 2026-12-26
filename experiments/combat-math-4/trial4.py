"""Single-turn entrance. Evaluation and identifiers live only on controller side."""
from ctx4 import *
def decode(word):return [int(k,16)for k in format(int(word),'x')]if int(word)else []
def show(path):return ' '.join(live3.WORDS[k]for k in path)
def query(st,hp,mask,depth,mode,cap=2000000,reset=1):
    g,h,b,e,d=st
    assert mask in (4,12)and g[0]in(7,0)
    return ' '.join(map(str,(cap,reset,mask,depth,*g,*b,*h,e,d,mode,hp))).encode()
def parse(data):
    header,*tail=data.split(b'|');a=header.split()
    p,v,*rest=a
    names='nodes edges hits states menus ns trigger hitL hitR gate_ns base_ns fallback'.split()
    row=dict(path=decode(p),v=float(v),base=decode(a[14]),base_value=float(a[15]),**dict(zip(names,map(int,a[2:14]),strict=True)))
    row.update(zip('extra_nodes extra_edges draw_edges windows leaves pool fast hit_cache miss_cache skips'.split(),map(int,a[16:]),strict=True))
    if tail:
        row['events']=[]
        for r in tail:
            v=r.split();assert len(v)==22
            row['events'].append([list(map(int,v[:11])),list(map(int,v[11:21])),float(v[-1])])
    return row
def proof(r):
    if r['mask']!=4:return None
    s=r['name'];p=Z4/f'proof/{s}.gz'if s.startswith('P')else Z3/f'proof/main-{s}.gz'
    ref=read(p)
    assert ref['root']==r['public'] and ref['lo']==ref['hi']and ref['mass']=='0'
    return ref
def score(r,row):
    p=proof(r)
    if p:
        c,l,u=p['options'][show(row['path'])]
        assert l==u
        return dict(V=p['lo'],Q=l,regret=str(F(l)-F(p['lo'])),paid=c)
    return dict(V='',Q='',regret='',paid='')
def runquote(u,r,mode,depth,trace=False):
    msg=query(r['st'],r['hp'],r['mask'],depth,mode)
    gate()
    # Cold search each time. Repeat small quotes only to resolve Windows CPU ticks.
    pilot=parse(u.ask(msg));assert pilot['path']and pilot['v']>=0
    n=min(256,max(1,round(85000000/max(1,pilot['ns']))))
    values=[];a=clock2(u)
    for _ in range(n):
        q=parse(u.ask(msg));assert q['path']==pilot['path']and q['v']==pilot['v'] and q['nodes']==pilot['nodes']
        values.append([q['ns'],q['gate_ns'],q['base_ns']])
    timing=cost2(a,clock2(u))
    sample=sorted(values)[n//2]
    info=dict(pilot=pilot,times=values,n=n,median=sample,clock=timing,score=score(r,pilot))
    if trace and pilot['trigger']:
        x=parse(u.ask(query(r['st'],r['hp'],r['mask'],depth,mode,reset=2)))
        assert x['path']==pilot['path']and x['v']==pilot['v']
        info['events']=x.get('events',[])
    return info
def test(tag,part,arms):
    roots=read(Z4/'roots.gz');u=Engine4(tag)
    keys={'D2':(2,2),'D3':(2,3),'D5':(2,5),'A':(5,2),'B':(6,2),'C':(8,2),'B2':(9,2),'B3':(10,2),'B4':(11,2)}
    keys.update(C1=(10,2),U=(11,2))
    try:
        for idx,r in enumerate(roots):
            if (part=='fixed')!=(idx<5):continue
            a=arms.split(',');off=idx%len(a)
            for k in a[off:]+a[:off]:
                name=r['name'];dest=f'runs/{tag}/{name}-{k}.gz'
                if (Z4/dest).exists():continue
                z=runquote(u,r,*keys[k],trace=k in ('A','B')and idx<5)
                z.update(id=name,public=r['public'],tag=tag,arm=k)
                put4(dest,z)
                p=z['pilot'];reg=z['score']['regret']
                print(name,k,show(p['path']),p['trigger'],round(float(F(reg)),3)if reg else '-',p['nodes'],p['windows'],round(z['median'][0]/1e6,4),round(z['clock']['cpu']/z['n']/1e6,4))
    finally:u.close()
if __name__=='__main__':test(*sys.argv[1:])
