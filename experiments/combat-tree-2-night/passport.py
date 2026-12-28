"""Isolate simultaneous zero-price cards and an automatic source."""
from coins import *
import copy
def engine(files):
    # Fresh status: preserve in hand unless that specific instance was eaten.
    z=files['effects.rs']
    k='    let mut n = 0;\n    for (j, w) in items(s.h, verify) {'
    head,rest=z.split('pub(crate) fn random_fold',1)
    t,tail=rest.split('#[cfg(test)]',1)
    t=patch(t,k,'    let mut picked_free=false;\n'+k)
    t=patch(t,'        merge(&mut found, y, w)','''        if s.x[CHEAP]==1+j as u8 && !picked_free{
            picked_free=true;
            if w>1{merge(&mut found,y,w-1)}
            y.x[CHEAP]=0;
            merge(&mut found,y,1)
        }else{merge(&mut found,y,w)}''')
    files['effects.rs']=head+'pub(crate) fn random_fold'+t+'#[cfg(test)]'+tail
    k='if !restricted(s) || s.x[CHEAP]!=0 || size(s.h)>=10{return 0}'
    files['generation.rs']=patch(files['generation.rs'],k,k+'''
        // No response until a second hand-replacement item is gone.
        if s.x[POT]==44 || s.x[SECOND_POTION]==44{return 0}
        // Cards which redraw Strike recursively are not in this profile.
        if id==23 && g.cards[..g.n].iter().any(|c|c.kind==125){return 0}''')
    # Once Stampede takes control only one mandatory EndTurn remains.
    k='            assert_eq!(y.x[CHEAP], 0);'
    files['forced.rs']=patch(files['forced.rs'],k,'''            if y.x[CHEAP]!=0{
                assert!(restricted(&s)&&s.x[EXTRA_STAMP]==0&&s.x[EDGE]>=65);
                assert_eq!(s.x[STAMPEDE],2);
            }''')
    # A single non-reentrant auto strike borrows the free slot and returns
    # it untouched, even if an unplayed generated card shares that tag.
    z=files['powers.rs']
    for y in ['y','z']:
        k=f'assert_eq!({y}.x[CHEAP], 0);'
        z=patch(z,k,f'let saved={y}.x[CHEAP];if saved!=0{{assert!(restricted({y}) && {y}.x[EDGE]<65);}}')
    k='let out = play(g, child.state, if j == 3 { 93 } else { 88 + j as u8 });'
    z=patch(z,k,k.replace('let out','let mut out')+'\n                out.state.x[CHEAP]=saved;')
    k='            *z = out.state;'
    files['powers.rs']=patch(z,k,k+'\n            z.x[CHEAP]=saved;')
    files['generation.rs']+="""
#[cfg(test)]
mod voucher_test{
    use super::*;
    #[test]
    fn partial_consumption(){
        let mut g=Game::default();g.n=1;g.cards[0]=result_at(3).unwrap();g.enemy=100;
        let mut s=State::default();s.x[0]=40;s.x[CHEAP]=1;s.h=3;
        for audit in [false,true]{
            let (n,v)=random_fold(&g,s,1,audit);
            assert_eq!(n,3);
            assert_eq!(v.iter().filter(|(x,_)|x.x[CHEAP]==0).map(|x|x.1).sum::<u64>(),1);
            assert!(v.iter().all(|x|x.0.h==2));
        }
    }
}
"""

@lru_cache(1)
def projectors():
    w=install()
    advance=w.edge8;translate=w.swarm8.translate;joint=w.swarm8.joint;view=w.project8
    def screen(g,s,b):
        if getattr(g,'restricted',False)and g.marks:
            active=w.view7(g,s)
            if active is not g:
                q=copy.copy(g)
                q.slot=active.slot
                return view(q,s,b)
        return view(g,s,b)
    def payment(g,s,a,m,hp,nf):
        if w.wire7.ppdrink(s,a) and g.enemy==w.swarm8.SWARM:
            return w.edge7(g,s,a,m,hp,nf)
        if g.enemy==w.swarm8.SWARM and a==0 and s[185] and 'board'in nf:
            return mixed(g,s,a,m,hp,nf)
        return advance(g,s,a,m,hp,nf)
    def project_menu(g,s,f,core):
        if s[27]==18 and g.pp:
            assert f['detail']==['CombatResolveChoice { option: Some('+str(j)+') }'for j in range(3)]+['CombatResolveChoice { option: None }']
            return {98+i:i for i in range(4)}
        return translate(w.view7(g,s),s,f,core)
    def match(g,s,a,u,hp,nf,pr):
        active=w.view7(g,s)
        if active is not g:
            # The native inventory has the visible grant already. Preserve
            # the immutable wire header when evaluating the actual rule.
            g=copy.copy(g);g.bin=active.bin;g.bit=active.bit
        return joint(g,s,a,u,hp,nf,pr)
    project_child=w.wire7.view7
    def visible(g,s):
        b=project_child(g,s)
        if b is not g and b.hp!=g.hp:
            b=copy.copy(b)
            b.hp=g.hp
        return b
    w.wire7.view7=visible
    w.project8=w.check.project=w.wire7.project7=screen
    w.edge8=payment;w.swarm8.translate=project_menu;w.swarm8.joint=match
    return w
def mixed(g,s,a,u,hp,nf):
    """A random shield target, a deal, an intent and deferred fees."""
    from fractions import Fraction
    w=projectors()
    assert 'board'in nf
    b=nf['board'];paid=sum(max(0,x-y)for x,y in nf['paid'])
    fee,draw,turn,d,opts=u.step(g,s,a)
    found=Counter();q=w.view7(g,s)
    assert sum(n for n,_ in opts)==d
    def walk(x,mass,cost):
        if x[243] or x[138]:
            assert u.menu(g,x)==[0]
            c,_,_,r,ys=u.step(g,x,0)
            assert sum(n for n,_ in ys)==r
            for n,y in ys:walk(y,mass*Fraction(n,r),cost+c)
        elif cost==paid and b['hp']==x[123]:
            try:w.project8(g,x,b)
            except AssertionError:return
            found[x]+=mass
    for n,x in opts:
        if x[0]==q.bin(b['hand']):walk(x,Fraction(n,d),fee)
    ((z,p),)=found.items()
    return z,paid,p.numerator,p.denominator
def rats(dst='rats2'):
    fam={r['rank']:dict(r,key=r['rank']) for r in permitted()}
    suite({'D':land(3,22000)},'v19',dst,['32138'],fam=fam,entry=normal)
def hard(f):
    from hardships import begin
    projectors()
    return begin(f,lambda f:restricted(f,True))
def normal(f):
    projectors()
    return ordinary(f)
def grouped():
    fam={r['rank']:dict(r,key=r['rank'])for r in permitted()}
    assert list(fam)==get('coinsDEV/lock.json')['keys']
    suite({'D':land(3,22000)},'v19','capsules',list(fam),fam=fam,entry=normal)
def rescue():
    suite({'D':land(3,22000)},'v19','chanceB',['18_5','23_7','11_5'],entry=hard)
def again():
    issue=failures()
    check=[x for x in get('coinsDEV/lock.json')['keys'] if x in issue]
    fam={r['rank']:dict(r,key=r['rank']) for r in permitted()}
    suite({'D':land(3,22000)},'v19','chanceDEV',check,fam=fam,entry=normal)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
