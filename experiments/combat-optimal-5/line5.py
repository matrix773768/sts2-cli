"""Separate approximate mechanism demo, no offline values or cross-combat cache."""
from profile5 import *
def fast(g,s,m,allowed,step):
    logs=[]
    if len(allowed)==1:return allowed[0],logs
    for t,limit in [(3,1400000),(2,500000),(1,300000)]:
        start=stamp(m);q=m.solve(g,s,t,mode=3,limit=limit,cap=90000);end=stamp(m)
        logs.append(dict(t=t,wall=end[0]-start[0],cpu=end[1]-start[1],peak=end[2],answer=q))
        if 'act'in q:return q['act'],logs
    raise ValueError(('budget',logs))
def cold(lab,m,inp,z):
    frames=lab(**inp,actions=z['tape'])
    assert len(frames)==1+len(z['states'])
    root=history(frames[0],inp);g=Game(root);g.maxhp=root['board']['max_hp'];s=g.init
    loss=0;h=root['board']['hp']
    for f,q,nf in zip(frames[:-1],z['states'],frames[1:],strict=True):
        past=tuple(map(int,q['state']))
        assert past==s[:len(past)] and not any(s[len(past):]) and sha(raw(f))==q['public']
        a=q['action']
        assert compare(g,s,m,f)[a]==q['idx']==nf['index']
        s,paid,w,d=audit_edge(g,s,a,m,h,nf)
        assert (paid,w,d)==(q['price'],q['weight'],q['den'])
        loss+=paid;h=(s[123] if s else nf['settled']) if g.x[121]else h-paid
    assert s is None and sha(raw(frames[-1]))==z['terminal']and loss==z['loss']and (h==0)==bool(z['dead'])
def actual(ver,domain,rows,tag,chooser=fast):
    lab=Probe();m=Machine(ver)
    for r in rows:
        safe()
        a=J/f'extension/{tag}/{domain}/{r}.gz';inp=prefix(r,domain)
        if not a.exists():
            start=stamp(m)
            z=play(lab,m,inp,chooser);end=stamp(m)
            z.update(at=now(),ver=ver,policy=chooser.__name__,cpu=end[1]-start[1],wall=end[0]-start[0],peak=end[2],rank=r,
                domain=domain,tag=tag,src=hashfile(HOME/'line5.py'),engine=m.meta['src'])
            store(a,z)
        z=read(a)
        assert z['engine']==m.meta['src']
        print(r,z['loss'],z['dead'],len(z['tape']),z['wall']//1000000,flush=True)
    lab.close();m.close()
    lab=Probe();m=Machine(ver)
    for r in reversed(rows):cold(lab,m,prefix(r,domain),read(J/f'extension/{tag}/{domain}/{r}.gz'))
    lab.close();m.close()
    store(f'extension/{tag}/{domain}-checked.json',dict(ver=ver,files=source(J/f'extension/{tag}/{domain}'),rows=rows))
if __name__=='__main__':actual('m2','dev',BATCH1,'e1r')
