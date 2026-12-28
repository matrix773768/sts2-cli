"""Bound a one-turn policy swap on the SAME histories. Evaluation only."""
from matron_four import *
def receipt(a,t):
    return fields([get(f'mat-pass/{a}/f{t}.json')],'F')[0]
def stream(a,exe):
    with subprocess.Popen([exe,'22','walk'],cwd=exe.parent,stdin=-1,stdout=-1)as p:
        try:
            p.stdin.write(root());p.stdin.flush()
            states=[];u=[];reach=[];turn=0
            for line in p.stdout:
                if line.startswith(b'Q '):
                    _,n,r,s=line.rstrip().split(b' ',3)
                    states.append(s);u.append(int(n));reach.append(int(r))
                if line.startswith(b'ISSUE '):
                    turn+=1
                    assert list(map(int,line.split()[1:]))==[turn,len(states)]
                    if turn<=8:
                        z=get(f'mat-pass/{a}/a{turn}.gz')
                        assert z['id']==sha(b'\n'.join(states))
                        answers=z['rows']
                        msg=' '.join(str(q[0])for q in answers)
                    else:msg=' '.join('0'for _ in states)
                    p.stdin.write((msg+'\n').encode());p.stdin.flush()
                if line.startswith(b'F '):
                    if turn<=8:
                        f=receipt(a,turn)
                        assert f==list(map(int,line.split()[1:]))
                        assert f[7]==sum(u) # no wins before T8
                        if turn>=4:
                            cache={}
                            for s,n,r,q in zip(states,u,reach,answers,strict=True):
                                y=cache.setdefault(s,[0,0,q])
                                assert y[2]==q and n*y[1]==r*y[0]
                                y[0]+=n;y[1]+=r
                            yield turn,cache
                    states=[];u=[];reach=[]
            assert turn>=8 and not p.wait()
        finally:
            if p.poll()is None:p.kill()
def extract(dst='mat-contrast',limit='4500'):
    exe=OUT/'ml6/proof.exe'
    assert pin(exe)==get('ml6/proof.json')['exe']
    sides=['Rotate','Press']
    keep(dst+'/plan.json',dict(sha=pin(exe),host=pin(executable('v50')),sides=sides,limit=int(limit),
        task='Replace only T4, T5, T6, T7 or T8, original prefix and optimal suffix, highest p times optimal win first. Post hoc.'))
    for (t,x),(j,y)in zip(stream(sides[0],exe),stream(sides[1],exe),strict=True):
        assert t==j
        for a,g,h in [(sides[0],x,y),(sides[1],y,x)]:
            data=sorted(g,key=lambda s:-g[s][0])[:int(limit)]
            records=[[s.decode(),*g[s],h[s][2]if s in h else None] for s in data]
            total=sum(z[0]for z in g.values())
            keep(f'{dst}/{a}/{t}.gz',dict(n=len(g),rows=records,total=total))
            print(a,t,len(g),[(k,sum(v[1]for v in records[:k])/total,sum(v[4]is None for v in records[:k]))for k in (250,900,2400,len(records))],flush=True)
if __name__=='__main__':extract(*sys.argv[1:])
