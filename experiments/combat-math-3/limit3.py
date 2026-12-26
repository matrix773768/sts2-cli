"""Small pre-seal boundary probe only. Unchanged X never accepts a stacked-Rage root."""
from valid3 import *
def main():
    p=Probe('g3');u=X('x2');out=[]
    try:
        for v in read(Z3/'open.json')['development']:
            inp=case(v,0,['RageCard','ShrugItOff','Inflame','Bloodletting'])
            f,=p(**inp);g=assemble(f);tape=[]
            for k in range(2):
                idx=f['detail'].index('EndTurn');tape.append(idx);f,=p(actions=[idx])
            def opts():return {encode(g,a):(a,k)for a,k in check.menu(g,f).items()}
            if not {7,13}<=opts().keys():continue
            for code in (7,13):
                _,idx=opts()[code];tape.append(idx);f,=p(actions=[idx])
            if 7 not in opts():continue
            a,idx=opts()[7]
            x=witness(p,u,inp,[6,6,7,13]);assert x['tape']==tape
            nf,=p(actions=[idx]);tape.append(idx)
            seq=p(**inp,actions=tape);s=g.init
            for frame,target,k in zip(seq[:-1],seq[1:],tape):
                m=check.compare(g,s,u.large,frame)
                act=next(v for v,j in m.items()if j==k)
                before=s;s,paid,w,d=check.audit_edge(g,s,act,u.large,frame['board']['hp'],target)
            cost,support=u.expand(pack(g,before),g.mask,f['board']['hp'],7)
            assert nf==seq[-1] and s[38]==6 and next(iter(support))[0][-1]&1
            try:pack(g,s)
            except AssertionError:pass
            else:raise AssertionError('second activation not rejected')
            out.append(dict(inp=inp,tape=tape,native=nf['board']['powers'],wide=s[38],compact=3,history=sha(raw(seq)),prefix=x))
            print(v,out[-1]['native']);break
    finally:p.close();u.close()
    print('witnesses',len(out));put3('limits.gz',out)
if __name__=='__main__':main()
