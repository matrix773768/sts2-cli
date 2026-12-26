"""Independent wide action support, native menu and paid HP witnesses."""
from live3 import *
def norm(y):
    g,h,b,e,d=y;v=list(g)
    for j in range(2):
        if not v[j+1]:v[j+3]=v[j+8]=0
    return tuple(v),h,b,e,d
def diff(u,g,s,hp,act):
    code=encode(g,act);z=pack(g,s)
    cost,got=u.expand(z,g.mask,hp,code)
    v,draw,turn,den,rows=u.large.step(g,s,act)
    ref=Counter();seen=Counter()
    for y,p in got.items():seen[norm(y)]+=p
    if v<hp:
        for n,x in rows:
            if any(x[3:5]):ref[norm(pack(g,x))]+=F(n,den)
    assert cost==min(hp,v) and seen==ref,(z,code,hp,cost,v,len(ref),len(seen),list((seen-ref).items())[:1],list((ref-seen).items())[:1])
    return [code,cost,len(seen),sha(raw(sorted([[k,str(p)]for k,p in seen.items()])))]
def witness(p,u,inp,path,full=True):
    f,=p(**inp);g=assemble(f);s=g.init;hp=64;tape=[];log=[];counts=Counter()
    for code in path:
        menu=check.compare(g,s,u.large,f);a=next(k for k in menu if encode(g,k)==code)
        x=pack(g,s);opts=[diff(u,g,s,hp,k)for k in (menu if full else [a])]
        nf,=p(actions=[menu[a]]);tape.append(menu[a])
        y,paid,w,d=check.audit_edge(g,s,a,u.large,hp,nf)
        log.append(dict(z=x,hp=hp,action=code,menu=list(menu),public=sha(raw(f)),options=opts,paid=paid,weight=[w,d],next=pack(g,y)if y else None))
        counts.update(edges=len(opts),successors=sum(v[2]for v in opts),steps=1)
        hp-=paid;f=nf;s=y
    return dict(inp=inp,mask=g.mask,path=path,tape=tape,log=log,hp=hp,settled=f.get('settled'),counts=counts)
def opening(p,dev,i,deck,need):
    for v in dev:
        inp=case(v,i,deck);f,=p(**inp);g=assemble(f)
        if set(need)<={encode(g,x)for x in check.menu(g,f)}:return inp
    raise ValueError(deck,need)
def direct(p,u,dev):
    def path(name,i,deck,need,actions):
        if (Z3/f'qa/{name}.gz').exists():return
        inp=opening(p,dev,i,[math5.KINDS[k]for k in deck],need)
        x=witness(p,u,inp,actions);put3(f'qa/{name}.gz',x)
        print(name,x['hp'],[v['paid']for v in x['log']],x['counts'])
    path('zero',7,[10],[3,5,14],[3,5,14,6])
    path('power',0,[8,10],[1,14,15],[15,1,14,6,6,6])
    path('order',0,[8,10],[1,14,15],[1,15,14,6])
    path('rage',19,[28,12],[7,9],[7,9,6,6])
    path('late',19,[28,12],[7,9],[9,7,6])
    path('draw',4,[28,7],[7,13,1],[7,1,13,6,6,6])
    path('mix',7,[7,10,8],[14,13,15],[14,15,13,6,6,6])
    path('boost',7,[8,12],[15,3,9],[15,3,6])
    for bad in [['Inflame+'],['Bloodletting','Bloodletting'],['Headbutt']]:
        f,=p(**case(dev[0],7,bad))
        try:assemble(f)
        except AssertionError:continue
        raise AssertionError(bad)
    f,=p(**req(dev[0],7,3));g=assemble(f);s=list(g.init);s[27]=1
    try:pack(g,s)
    except AssertionError:return
    raise AssertionError('pending')
def compact(p,u,dev):
    print('layout',u.ask(b'size'))
    for idx,(i,kinds,t)in enumerate([(7,[7],5),(7,[7,10],4),(0,[10],4),(7,[8,10],3),(19,[28,7],3),(4,[7,10,8],3)]):
        dest=f'bench/{idx}.gz'
        if (Z3/dest).exists():continue
        inp=opening(p,dev,i,[math5.KINDS[k]for k in kinds],[CODES[LANES.index(k)]for k in kinds])
        f,=p(**inp);g=assemble(f);z=pack(g,g.init);a=clock2(u)
        q=u.plan(z,g.mask,t,64,2000000,2,True);clock=cost2(a,clock2(u));print(idx,q,clock['cpu'])
        if q['path']:
            row=witness(p,u,inp,q['path'])
            put3(dest,dict(row=row,quote=q,clock=clock))
if __name__=='__main__':
    p=Probe('g3');u=X('x1');dev=read(Z3/'open.json')['development']
    try:
        direct(p,u,dev);compact(p,u,dev)
    finally:u.close();p.close()
