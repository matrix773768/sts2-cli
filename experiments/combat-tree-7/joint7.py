"""Combined controller shares a tree between the historical screen and the new legal challenge."""
from adapt7 import *
from attest7 import confirm
R6PLAN=[6,15800,5,4,760,2,4,0]
def exact_low():
    return param(post=6200,depth=2,style=15,share=14,look=3,calls=4,near=81,gate=64,target=1)
def rank_plan():
    return param(post=18600,depth=3,style=15,share=18,look=3,calls=5,near=85,gate=128,target=3)
def joint(p,r,key,z,b=58,m=0,log=0,s=None,legacy=R6PLAN):
    v=ask(p,r,'mix7',[*old.cfg(m,b),*legacy,*z,key,log,int(s!=None),*([*s,2]if s!=None else [])])
    validjoint(v,s==None)
    return v
def validjoint(v,whole=True):
    if whole:assert old.check(v)
    assert not v.get('F')and not v.get('F7')
    h=take(v);turn=1
    for j,t in enumerate(v['T']):
        if whole:assert t[7]==turn and t[16]==(v['T'][j+1][14]if j+1<len(v['T'])else v['B'][0][2])
        turn+=t[8]
        assert t[11]==sum(a[2]for a in v.get('M7',[])if a[0]==j)+sum(a[12]for a in v.get('J',[])if a[0]==j)
        if not t[4]:assert h==None or j<h
        elif h==j:
            assert t[4]in (1,5,6)
            if t[4]==6:
                u=v['J'][-1];assert u[0]==h and u[4]==1 and u[5]>u[8]and u[2]!=u[3]==u[7];bound=u[9]
            else:
                u=v['J7'][-1];assert u[0]==h and u[2]==t[4]and u[16]<u[11]and t[2]==1;bound=u[17]
            if whole:assert sum(a[3]for a in v['T'][h:])<=bound
        else:
            assert t[4]==(7 if v['T'][h][4]==6 else 2)and t[2]==1 and t[13]==t[3]
    if whole:assert v['B'][0][3]==sum(a in DRINK for a in flat(v))
def cross(b,v,t6=None):
    h=take(v)
    assert old.tape(b)[:h]==old.tape(v)[:h]
    if t6:
        assert old.tape(t6)[:h]==old.tape(v)[:h]
        if h!=None and v['T'][h][4]==6:assert old.tape(t6)==old.tape(v)
    if h==None:assert b['B'][0][:3]==v['B'][0][:3]
    elif v['T'][h][4]in (1,5):assert b['T'][h][1:4]==v['J7'][-1][6:9]
    return h
def checks(tag):
    pins();records=[];stats=Counter()
    with serve(tag)as p,pilot.serve('c')as p6,old.serve('v1',MODELS)as b4,ref()as alt:
        for lab,r,s,b,_ in diag():
            base=game(p,r,0,param(),b,s=s)
            prev6=pilot.game(p6,r,0,R6PLAN,log=0,state=s,budget=b)
            z=exact_low();v=joint(p,r,0,z,b,log=1,s=s)
            w=joint(p,r,478,z,b,s=s)
            assert old.tape(w)==old.tape(v) and w.get('J7')==v.get('J7')
            cross(base,v,prev6)
            if lab in ('53','126','313'):assert take(v)==0
            if lab=='478':assert take(v)==None
            if lab.startswith('392-'):assert take(v)==0
            certificate=None
            if take(v)==0 and v['T'][0][4]in(1,5):
                certificate=confirm(p,b4,alt,r,s,z,b,0,v['J7'][-1])
                stats.update(certificate['counts'])
            records.append([lab,base,prev6,v,certificate]);print(lab,v['T'][0][4],prev6['T'][0][4])
    save(f'check/joint-{tag}.gz',dict(rows=records,stats=stats))
if __name__=='__main__':checks(sys.argv[1])
