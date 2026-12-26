from test7 import *
# A second bottle finances equivalent post-install events when needed.
HIT='StrikeIronclad';DEF='DefendIronclad'
def probe(p,u,name,src):
    act={'AggressionCard':[HIT,0],'BarricadeCard':[DEF,DEF,0],'CrueltyCard':['Bash',HIT],'DarkEmbraceCard':['BurningPact',-1],
         'FeelNoPainCard':['BurningPact',-1],'HellraiserCard':[0],'Inflame':[HIT],'JuggernautCard':[DEF],
         'JugglingCard':[HIT,HIT,HIT],'RuptureCard':['Hemokinesis'],'Unmovable':[DEF,DEF],'ViciousCard':['Bash']}.get(name,[0])
    extra=[v for v in act if v in ('BurningPact','Hemokinesis')]
    for sd in domain('diagnostic'):
        inp=case(sd,'SHRINKER_BEETLE_WEAK',extra+([name]if src=='deck'else []))
        inp['control']['potions']=([PP]if src=='grant'else [])+['EnergyPotion']
        f,=p(**inp)
        hand=[c['kind']for c in f['board']['hand']]
        if Counter(a for a in act if a not in (0,-1))+Counter([name]if src=='deck'else [])-Counter(hand):continue
        if name=='StampedeCard'and HIT not in hand:continue
        tape=[];frames=[f];actions=[]
        def native(i):
            nonlocal f
            tape.append(i);f,=p(actions=[i]);frames.append(f)
        if src=='grant':
            native(next(j for j,t in enumerate(f['detail'])if t.startswith('DrinkPotion') and 'potion_slot: 0'in t))
            names=[q[0]for q in f['board']['choice']['options']]
            if name not in names:continue
            native(names.index(name))
        native(next(j for j,t in enumerate(f['detail'])if t.startswith('DrinkPotion')))
        native(playcard(f,name)[0]);idx=len(tape)
        for v in act:
            if v==0:native(f['detail'].index('EndTurn'))
            elif v==-1:native(0)
            elif playcard(f,v):native(playcard(f,v)[0])
            else:break
        else:
            if 'board'not in f:continue
            b=f['board'];pre=frames[idx]['board']
            if name=='HellraiserCard'and b['enemies'][0]['hp']==pre['enemies'][0]['hp']:continue
            if name=='BarricadeCard'and b['block']==0:continue
            if name=='JugglingCard'and len(b['hand'])!=len(pre['hand'])-2:continue
            g=Game7(frames[0]);s=g.init
            for bf,i,nf in zip(frames[:-1],tape,frames[1:],strict=True):
                menu=compare7(g,s,u,bf);a=next(a for a in menu if menu[a]==i)
                y,c,w,d=edge7(g,s,a,u,bf['board']['hp'],nf)
                assert y
                compare7(g,y,u,nf)
                actions.append([a,i,w,d,c]);s=y
            def obs(b):return [b['block'],b['energy'],b['hp'],len(b['hand']),b['enemies'][0]['hp'],b['powers']]
            return dict(name=name,src=src,inp=inp,tape=tape,frames=frames,actions=actions,pre=obs(pre),post=obs(b))
    raise RuntimeError('no discriminating case')
def run(tag):
    pins();p=Probe('g3');out=[];errors=[]
    try:
        for name in read(Z/'lead.gz')['rows']:
            for src in ['deck','grant']:
                with worker7(tag)as u:
                    try:
                        t=probe(p,u,name,src);out.append(t)
                        print(name,src,t['pre'][:5],t['post'][:5])
                    except Exception as e:
                        tb=e.__traceback__.tb_next;ctx=tb.tb_frame.f_locals
                        z=dict(name=name,src=src,error=traceback.format_exc()[-1350:],**{k:ctx[k]for k in ('inp','tape','frames','i','act','s','a')if k in ctx})
                        print(name,src,z['error'][-340:]);errors.append(z)
    finally:p.close()
    save('trigger/'+tag+'.gz',dict(ok=out,errors=errors))
if __name__=='__main__':run(sys.argv[1])
