from roots3 import *
def semantic(g,a):
    k,_,j=g.label(a).partition(':')
    return {'StrikeIronclad':'S','DefendIronclad':'D','Bash':'B','ShrugItOff':'R','end':'E'}[k]+j
def nextpos(st,k):
    g,h,b,e,d=st
    y,z,l,m,p=rules4.step(4,g,h,e,d,k)
    assert not p and not rules4.dead(y)and k!='R'
    return y,z,b,l,m
def panel(u,p,w,r,full):
    s=r['s'];st=state(r['root']);depth=r['t'];out={};wlog=[]
    def quote(t,model,mode='cold',z=st,reset=True):
        key=f'{mode}-{model}-{t}'
        if key not in out:
            a=meter(u.p)[0]
            q=u.quote(z,4,t,model,3000000,reset)
            q.update(cpu=meter(u.p)[0]-a,signature=same(z,q['path'])if q['path']else None)
            out[key]=q
        return out[key]
    orig=quote(depth,2)
    if not r['inside']:assert raw(orig['path'])==raw(r['b']) and abs(orig['v']-r['price']['value'])<1e-7
    warm=quote(depth,2,'keep',reset=False)
    assert orig['path']==warm['path'] and orig['v']==warm['v']
    if len(orig['path'])>=2:
        z=nextpos(st,orig['path'][0])
        a=quote(depth,2,'child_keep',z,False);b=quote(depth,2,'child_clear',z)
        assert a['path']==b['path']and a['v']==b['v']
        assert same(z,orig['path'][1:])==a['signature'] or abs(a['v']-orig['v'])<1e-7
    a=quote(2,2);b=quote(3,2);c=quote(2,3);d=quote(2,4)
    if depth>4 and b['signature']!=orig['signature']:quote(4,2)
    if a['signature']!=c['signature'] or full:
        quote(3,3);quote(depth,3)
    if full:
        for m in (12,13):quote(2,m)
    if full or any(q and q[-1]['t']==3 for q in r['quotes']):
        f=p(**req(s,7,1))[0];g=Game(f);g.maxhp=f['board']['max_hp']
        start=tuple(map(int,r['states'][0]))
        cache={}
        def walk(policy):
            x=start;seq=[];logs=[]
            for j in range(6):
                t=3 if not j or policy=='maintain'else 2
                if (x,t)not in cache:
                    a=clock2(w);q=w.solve(g,x,t,mode=3,limit=900000,cap=250000)
                    cache[x,t]=dict(q=q,t=t,**cost2(a,clock2(w)))
                entry=cache[x,t];logs.append(entry);q=entry['q']
                if 'act'not in q:return dict(policy=policy,path=seq,logs=logs)
                k=semantic(g,q['act']);seq.append(k)
                if k in ('E','R'):break
                loss,_,_,den,steps=w.step(g,x,q['act']);(n,x),=steps
                if not any(x[3:5]):break
            return dict(policy=policy,path=seq,signature=same(state(r['start']),seq),logs=logs)
        wlog=[walk(mode)for mode in ('maintain','drop')]
    print(s,dp.show(r['a']),dp.show(r['b']),'->',[(k,dp.show(v['path']))for k,v in out.items() if k.startswith('cold')], [a['path']for a in wlog])
    return dict(public=r['public'],out=out,wide=wlog)
def main():
    u=Engine('diag');p=Probe('g3');w=Solver('fast','big')
    try:
        for j,s in enumerate(read(Z3/'open.json')['roots'][:int(sys.argv[1])]):
            dest=f'effects/{s}.gz'
            r=read(Z3/f'main/{s}.gz')
            if 'root'not in r or (Z3/dest).exists():continue
            put3(dest,panel(u,p,w,r,j<4))
    finally:u.close();w.close();p.close()
if __name__=='__main__':main()
