from valid3 import *
def main():
    p=Probe('g3');u=X('x2')
    try:
        for v in read(Z3/'open.json')['development']:
            inp=case(v,0,['RageCard','ShrugItOff','Inflame','Bloodletting'])
            f,=p(**inp);g=assemble(f);s=g.init;tape=[]
            for k in (6,6):
                m=check.compare(g,s,u.large,f)
                idx=m[0];tape.append(idx);nf,=p(actions=[idx])
                s,_,_,_=check.audit_edge(g,s,0,u.large,f['board']['hp'],nf);f=nf
            m={encode(g,a):(a,j)for a,j in check.compare(g,s,u.large,f).items()}
            if not {7,13}<=m.keys():continue
            a,j=m[7];nf,=p(actions=[j]);tape.append(j)
            s,_,_,_=check.audit_edge(g,s,a,u.large,f['board']['hp'],nf)
            r=m[13][0];assert s[1]==0
            first=diff(u,g,s,nf['board']['hp'],r)
            _,_,_,den,rows=u.large.step(g,s,r)
            [(w,y)]=[(w,y)for w,y in rows if a in u.large.menu(g,y)]
            _,_,_,_,[(_,z)]=u.large.step(g,y,a)
            _,support=u.expand(pack(g,y),g.mask,nf['board']['hp'],7)
            assert z[38]==6 and next(iter(support))[0][-1]&1
            out=dict(inp=inp,tape=tape,public=sha(raw(nf)),R=first,chance=[w,den],wide=z[38],compact=3)
            print(out);put3('supported-counter.json',out);return
    finally:p.close();u.close()
    raise ValueError('unresolved')
if __name__=='__main__':main()
