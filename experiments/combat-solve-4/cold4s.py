"""Independent cold replay from physical witnesses, including unchosen native actions."""
from freeze4s import *
from checks4s import exact
from read_ss import native,full_charge,total_mass
def audit(r,x,lab,u,old):
    rank=r['rank']
    pair=read(Z4s/f'run/{rank}.gz');z=pair['D']
    assert z['mode']==1 and pair['U']['mode']==0 and not any(q['fast']for q in pair['U']['quotes'])
    refs={}
    for k in 'UD':
        full_charge(pair[k])
        seq,refs[k]=native(lab,r,x,pair[k],k)
    assert refs['D']==refs['U']and signature_ss(pair['U'])==signature_ss(z)
    assert z['terminal']==sha(raw(seq[-1]))
    compat=r['stage']in ('base','roster','profile')
    forced=[];witness=[];rolls=[];start=len(u.events)
    chosen=Counter();alternates=Counter()
    g=Extended(seq[0]);s=g.init;j=0;events=[];side=[];counts=Counter()
    assert g.code==z['code']
    for quote in z['quotes']:
        pre=s
        plan,mass=u.plan(g,pre,2)
        unseen=plan['unseen']
        assert {k:v for k,v in quote.items()if k not in ('real_outside','ns')}=={k:v for k,v in plan.items()if k!='ns'}
        checkfast=''
        for pos,a in enumerate(plan['path']):
            f,nf=seq[j:j+2]
            b=f['board'];hp=b['hp'];menu=check.compare(g,s,u,f)
            t=z['states'][j];idx=menu[a]
            assert t['state']==list(map(str,s)) and t['public']==sha(raw(f))
            assert t['idx']==idx==nf['index']and t['action']==a and t['menu']==sorted(menu)
            assert t['label']==g.label(a)and t['detail']==f['detail'][idx]
            fast=int(u.call(g,'route',s,a)[0]);assert fast in (0,1)
            audit_vars(f,s)
            if 1<=a<=64:
                name=math5.KINDS[g.tags[(a-1)//4][0]]
                if name in r['extra'] or name in r['unlock']:
                    chosen[name]+=1
                    if name in u.ir:assert not fast
            checkfast+='F'if fast else'U'
            assert checkfast[-1]==z['switch'][j]
            v=check.audit_edge(g,s,a,u,hp,nf)
            y,c,wt,den=v
            assert (t['weight'],t['den'],t['price'],t['paid'])==(wt,den,c,nf['paid'])
            if b['choice']:counts['choice']+=1
            if b['top']:counts['known']+=1
            if not b['bag'] and not b['top']:counts['empty']+=1
            if len(b['hand'])==10:counts['ten']+=1
            if a==0:counts['end']+=1
            if a==0 and any(v['attack']for v in b['enemies']):counts['attacked']+=1
            if t['label'].startswith(('PommelStrike','ShrugItOff','BattleTrance')):counts['draw_source']+=1
            if t['label'].startswith(('Bloodletting','BloodWall','Breakthrough','Hemokinesis')):counts['self']+=c
            cost,draw,turn,d,branches=u.step(g,s,a)
            assert all(n>0 for n,_ in branches)
            counts['branches']+=len(branches)
            if compat:
                assert old.menu(g,s)==sorted(menu)
                assert (cost,draw,turn,d,branches)==old.step(g,s,a)
                counts['old']+=1
            if pos+1<len(plan['path']):assert not(draw or turn)and len(branches)==1 and d==wt==den==1
            elif y is not None:
                assert total_mass(branches,mass,d)==(unseen,plan['den'])
                if plan['den']>1:counts['chance']+=1
            for b_act,ind in menu.items():
                if 1<=b_act<=64 and g.tags[(b_act-1)//4][0]in (43,121)and g.enemy in (7,107,110):
                    rolls.append([j,b_act,*exact(g,s,b_act,u),int(a==b_act)])
            u.step(g,s,a)
            meter=list(map(int,u.call(g,'meters',s)))
            witness.append([t['label'],meter])
            if a==0 and branches[0][1][79]==2:
                counts['post']+=1
                hands=[math5.KINDS[g.tags[l][0]] for l in range(len(g.tags))if (s[0]>>(8*l))&255 and g.data[l][3]]
                forced.append([j,hands,wt,den,len(branches)])
                if y is not None:counts['intermediate']+=1
            for act,ind in sorted(menu.items()):
                if act==a:continue
                name=g.label(act).split(':')[0].rstrip('+')
                if j and not b['choice'] and name not in set(r['unlock']+r['extra'])and not (act==0 and s[79]==1):continue
                alt=lab(**x['request'],actions=z['tape'][:j]+[ind])
                assert alt[-2]==f or (not j and check.history(alt[-2],x['request'])==f)
                out=check.audit_edge(g,s,act,u,hp,alt[-1])
                fee,n,tr,dd,vs=u.step(g,s,act)
                if compat:assert (fee,n,tr,dd,vs)==old.step(g,s,act)
                if out[0] is not None:
                    audit_vars(alt[-1],out[0]);check.compare(g,out[0],u,alt[-1])
                alternates[name]+=1
                side.append([j,act,ind,*out[1:],sha(raw(alt[-1])),sha(str(vs).encode())])
            events.append([j,fast,a,idx,c,wt,den,len(branches),sha(str(branches).encode())])
            j+=1;s=y
        assert quote['real_outside']==int(s is not None and s not in mass)
        if quote['real_outside']:assert j<len(z['states'])
    assert j==len(seq)-1 and s is None
    assert len(u.events)-start==len(z['events'])
    first=len(u.events)
    pos=0
    for q in z['quotes']:
        repeated,_=u.plan(g,tuple(map(int,z['states'][pos]['state'])),1)
        assert repeated['value']==q['value']
        pos+=len(q['path'])
    assert u.events[first:]==z['events']
    return dict(rank=rank,refs=refs,forced=forced,witness=witness,rolls=rolls,events=events,sides=side,counts=counts,chosen=chosen,alternates=alternates)
def reader():
    rows=locked();data=actual(rows);w=U3('prod')
    try:
        for j,r in enumerate(rows):
            path=f"cold/{r['rank']}.gz"
            if (Z4s/path).exists():continue
            lab=Host();u=Logged('candidate')
            try:
                print(j+1,r['rank'],end=' ')
                v=audit(r,data[r['entry']],lab,u,w);put4s(path,v)
                print(len(v['events']),len(v['sides']))
            finally:lab.close();u.close()
    finally:w.close()
if __name__=='__main__':reader()
