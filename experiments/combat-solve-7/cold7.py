"""Independent cold replay from physical witnesses, including unchosen native actions."""
from wire7 import *
from checks4s import exact
from read_ss import native,full_charge,total_mass
def drink7(s,a):return ppdrink(s,a)or isdrink(s,a)
def audit(r,x,lab,u,tag,pair):
    rank=r['rank']
    z=pair['D']
    assert z['mode']==1 and pair['U']['mode']==0 and not any(q['fast']for q in pair['U']['quotes'])
    refs={}
    for k in 'UD':
        full_charge(pair[k])
        seq,refs[k]=native(lab,r,x,pair[k],k)
    assert refs['D']==refs['U']and signature_ss(pair['U'])==signature_ss(z)
    assert z['terminal']==sha(raw(seq[-1]))
    forced=[];witness=[];rolls=[];start=len(u.events)
    chosen=Counter();alternates=Counter()
    g=Game7(seq[0]);s=g.init;j=0;events=[];side=[];counts=Counter()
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
                name=math5.KINDS[view7(g,s).tags[(a-1)//4][0]]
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
            if drink7(s,a):
                # The 32,736 outcomes are read by rank. Check visible choice,
                # independent complement, and native tape instead of materializing them.
                names=[o[0]for o in nf['board']['choice']['options']]
                assert y[27]==18 and list(y[139:142])==(pids(nf["board"])if ppdrink(s,a)else ids(names))
                assert pos+1==len(plan['path']) and len(set(mass))==3
                assert all(t[27]==18 and len(set(t[139:142]))==3 for t in mass)
                denom=4896 if ppdrink(s,a)else 32736
                assert (unseen,plan['den'])==(denom-3,denom)
                cost,draw,turn,d,branches=0,1,0,denom,[(1,y)]
            else:
                cost,draw,turn,d,branches=u.step(g,s,a)
            assert all(n>0 for n,_ in branches)
            counts['branches']+=len(branches)
            if pos+1<len(plan['path']):assert not(draw or turn)and len(branches)==1 and d==wt==den==1
            elif y is not None:
                if not drink7(s,a):assert total_mass(branches,mass,d)==(unseen,plan['den'])
                if plan['den']>1:counts['chance']+=1
            for b_act,ind in menu.items():
                if 1<=b_act<=64 and view7(g,s).tags[(b_act-1)//4][0]in (43,121)and g.enemy in (7,107,110):
                    rolls.append([j,b_act,*exact(g,s,b_act,u),int(a==b_act)])
            if not drink7(s,a):u.step(g,s,a)
            meter=[0]*16 if drink7(s,a)else list(map(int,u.call(g,'meters',s)))
            witness.append([t['label'],meter])
            if a==0 and branches[0][1][79]==2:
                counts['post']+=1
                hands=[math5.KINDS[view7(g,s).tags[l][0]] for l in range(len(g.tags))if (s[0]>>(8*l))&255 and g.data[l][3]]
                forced.append([j,hands,wt,den,len(branches)])
                if y is not None:counts['intermediate']+=1
            for act,ind in sorted(menu.items()):
                if act==a:continue
                name=g.label(act).split(':')[0].rstrip('+')
                if j and act not in (82,83,84,85,86,87,91,92,94,95,96,97) and not b['choice'] and not s[139] and name not in set(r['unlock']+r['extra'])and not (act==0 and s[79]==1):continue
                alt=lab(**x['request'],actions=z['tape'][:j]+[ind])
                assert alt[-2]==f or (not j and check.history(alt[-2],x['request'])==f)
                counts['last_side_step']=j;counts['last_side_action']=act
                out=check.audit_edge(g,s,act,u,hp,alt[-1])
                if drink7(s,act):vs=[(1,out[0])]
                else:fee,n,tr,dd,vs=u.step(g,s,act)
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
    counts.pop('last_side_step',None);counts.pop('last_side_action',None)
    return dict(rank=rank,refs=refs,forced=forced,witness=witness,rolls=rolls,events=events,sides=side,counts=counts,chosen=chosen,alternates=alternates)

def pick_path(r,tag,part):
    case_id=r['case']
    folder='pilot'if tag=='b0' and (r['role']=='pilot'or r['target']=='C06')else 'b0'if tag=='b0'else part
    return Z/f'{folder}/{tag}/{case_id}.gz'
def cold(tag,part):
    if part=='final':
        from lock7 import locked
        locked()
    rows=[r for r in chosen7()if part=='final'or r['role']!='transfer']
    data=actual(rows)
    for r in rows:
        k=r['case'];path=pick_path(r,tag,part)
        pair=read(path)
        out=f'cold/{tag}/{k}.gz'
        if (Z/out).exists():continue
        if 'D'not in pair or 'U'not in pair or any('error'in e for e in pair.values()):
            save(out,dict(failed='incomplete',source=hashfile(path)));continue
        lab=Host()
        try:
            with worker7(tag)as u:
                z=audit(r,data[r['entry']],lab,u,tag,pair)
                print(k,len(z['events']),len(z['sides']))
        except Exception as exc:
            z=dict(failed=traceback.format_exc()[-1550:])
            tb=exc.__traceback__
            while tb:
                if tb.tb_frame.f_code.co_name=='audit':
                    ctx=tb.tb_frame.f_locals
                    z.update({i:ctx[i] for i in ['j','act','a','idx','ind','name','counts']if i in ctx})
                tb=tb.tb_next
            print(k,z.get('j'),z.get('name'),z['failed'][-350:])
        finally:lab.close()
        save(out,dict(z,source=hashfile(path)))
if __name__=='__main__':cold(*sys.argv[1:])
