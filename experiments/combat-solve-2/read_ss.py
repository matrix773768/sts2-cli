"""Read-only battle reader. Reconstruct every state, native trace and selected
support, including entries where the live result missed all representatives."""
from freeze_ss import *
def native(lab,r,x,z,mode):
    lab.load(x,r)
    tape=z['tape'] if 'tape'in z else z['row']['tape']
    seq=lab(**x['request'],actions=tape)
    assert [v['index']for v in seq[1:]]==tape and len(seq)==len(tape)+1
    assert 'board'not in seq[-1]
    proof=z.get('full',z)
    assert proof['init']==sha(raw(seq[0]['board']))==sha(raw(x['f']['board']))
    if mode!='P':check.history(seq[0],x['request'])
    assert proof['fingerprint']==sha(raw(seq))
    assert proof['paid']==[v['paid']for v in seq[1:]]
    assert proof['settled']==seq[-1]['settled']and proof['dead']==int(seq[-1]['settled']==0)
    costs=[sum(max(p-q,0)for p,q in f['paid'])for f in seq[1:]]
    plays=[f['detail'][a]for f,a in zip(seq,tape)]
    assert sum(costs)==proof['loss']==z['loss']
    if mode=='P':assert z['record']['verified']and z['record']['verification']=='FULL'
    return seq,dict(loss=sum(costs),dead=proof['dead'],drink=sum(t.startswith('DrinkPotion')for t in plays),
        discard=sum(t.startswith('DiscardPotion')for t in plays),card_loss=sum(c for c,t in zip(costs,plays) if t.startswith('PlayCard')),
        tape=sha(raw(tape)),receipt=sha(raw(seq)))
def summary(z):
    return [z[k]for k in ('states','code','full','tape')]+[{k:v for k,v in q.items()if k not in ('fast','guards')}for q in z['quotes']]
def full_charge(z):
    t=cost2(z['before'],z['after'])
    assert t['cpu']==z['cpu']and t['wall']==z['wall']and t['physical']==z['physical']
def audit(r,x,lab,u,w):
    rank=r['rank']
    pair=read(Zss/f'run/{rank}.gz');z=pair['D'];other=read(Zss/f'reverse/{rank}.gz')
    assert z['mode']==1 and pair['U']['mode']==0 and not any(q['fast']for q in pair['U']['quotes'])
    for group in [pair,other]:
        for k in 'UD':
            full_charge(group[k]);assert summary(group[k])==summary(z)
    if r['part']=='build':
        assert summary(read(Zss/f'repeat/{rank}.gz')['checked'])==summary(z)
    refs={}
    for arm in ('D','U','adapter'):
        if arm not in pair:continue
        assert arm!='adapter'or r['wide']
        seq,refs[arm]=native(lab,r,x,pair[arm],arm)
    assert ('adapter'in refs)==bool(r['wide'])
    if rank in PILOTSS:
        for arm,item in read(Zss/f'controls/{rank}.gz').items():
            _,refs[arm]=native(lab,r,x,item,arm)
    if (Zss/f'cost/{rank}.gz').is_file():
        for arm,item in read(Zss/f'cost/{rank}.gz').items():
            _,refs[arm]=native(lab,r,x,item,arm)
    seq,_=native(lab,r,x,z,'D')
    g=Extended(seq[0]);s=g.init;j=0;events=[];side=[];counts=Counter()
    assert g.code==z['code']
    for quote in z['quotes']:
        pre=s
        plan,mass=u.plan(g,pre,2)
        unseen=plan['unseen']
        assert {k:v for k,v in quote.items()if k!='real_outside'}==plan
        checkfast=''
        for pos,a in enumerate(plan['path']):
            f,nf=seq[j:j+2]
            b=f['board'];hp=b['hp'];menu=check.compare(g,s,u,f)
            t=z['states'][j];idx=menu[a]
            assert t['state']==list(map(str,s)) and t['public']==sha(raw(f))
            assert t['idx']==idx==nf['index']and t['action']==a and t['menu']==sorted(menu)
            assert t['label']==g.label(a)and t['detail']==f['detail'][idx]
            fast=int(u.call(g,'route',s,a)[0]);assert fast==lane(g,s,a)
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
            if s[29]<25:
                assert w.menu(g,s)==sorted(menu)
                assert (cost,draw,turn,d,branches)==w.step(g,s,a)
                counts['old']+=1
            if pos+1<len(plan['path']):assert not(draw or turn)and len(branches)==1 and d==wt==den==1
            elif y is not None:
                assert total_mass(branches,mass,d)==(unseen,plan['den'])
                if plan['den']>1:counts['chance']+=1
            # Every legal first class, new debuff targets, and pending choices.
            if j==0 or b['choice']or (s[29]>=25 and j==1):
                for act,ind in sorted(menu.items()):
                    if act==a:continue
                    if j==1 and not b['choice']and act<82:continue
                    alt=lab(**x['request'],actions=z['tape'][:j]+[ind])
                    assert alt[-2]==f or (not j and check.history(alt[-2],x['request'])==f)
                    out=check.audit_edge(g,s,act,u,hp,alt[-1])
                    fee,n,tr,dd,vs=u.step(g,s,act)
                    if s[29]<25:assert (fee,n,tr,dd,vs)==w.step(g,s,act)
                    if s[29]>=25 and act in (84,85,86,92):
                        slot=act-84 if act!=92 else 3
                        y2=list(s);y2[29]=0
                        if g.enemy in (0,18)and y2[17]:y2[17]-=1
                        else:y2[(63 if s[29]==25 else 62)if slot==3 else (12 if s[29]==25 else 9)+slot]+=3
                        assert dd==1 and not fee and vs==[(1,tuple(y2))]
                        counts['debuff']+=1
                    side.append([j,act,ind,*out[1:],sha(raw(alt[-1])),sha(str(vs).encode())])
            events.append([j,fast,a,idx,c,wt,den,len(branches),sha(str(branches).encode())])
            j+=1;s=y
        assert quote['real_outside']==int(s is not None and s not in mass)
        if quote['real_outside']:assert j<len(z['states'])
    assert j==len(seq)-1 and s is None
    return dict(rank=rank,refs=refs,events=events,sides=side,counts=counts)
def total_mass(branches,mass,d):
    assert mass and set(mass)<={s for w,s in branches}
    return sum(w for w,s in branches if s not in mass),d
def reader():
    rows=locked();data=actual(rows);w=Unit('w')
    try:
        for j,r in enumerate(rows):
            path=f"cold/{r['rank']}.gz"
            if (Zss/path).exists():continue
            lab=Host();u=Dual('final')
            try:
                print(j,r['rank'],end=' ')
                v=audit(r,data[r['entry']],lab,u,w);putss(path,v)
                print(len(v['events']),len(v['sides']))
            finally:lab.close();u.close()
    finally:w.close()
if __name__=='__main__':reader()
