from test7 import *
D1='DefendIronclad';S='StrikeIronclad';J='JuggernautCard';F='FeelNoPainCard';B='BurningPact';M='DarkEmbraceCard';L1='JugglingCard';U='Unmovable';H1='HellraiserCard'
def risks():
    # Name, supplied cards, legal prefix tokens, potions, opening condition.
    yield 'third-late',[L1],[S,L1,S,S],[],[]
    yield 'third-paid',[L1+'+','PerfectedStrike','Anger'],['SwiftPotion','EnergyPotion',L1,'Anger',S,S,'PerfectedStrike'],['SwiftPotion','EnergyPotion'],[]
    yield 'prior-block',[U],[D1,U,D1],[],[]
    yield 'power-block',[U,J],['EnergyPotion',J,'BlockPotion',U,D1],['BlockPotion','EnergyPotion'],[]
    yield 'multi-source',[J,F,B],[J,F,B,-1],[],[]
    yield 'deferred-draw',[M],[M,0],[],['AscendersBane']
    yield 'nodraw-cleanup',[M,'BattleTrance'],[M,'BattleTrance',0],[],['AscendersBane']
    yield 'nodraw-active',[M,'BattleTrance',B],[M,'BattleTrance',B,-1],[],[]
    yield 'order-1',[F,M,B],[F,M,B,-1],[],[]
    yield 'order-2',[F,M,B],[M,F,B,-1],[],[]
    yield 'nested',[H1,M+'+',B],[H1,M,B,-1],[],[]
    yield 'double-layer',[J,J],[J,J,D1],[],[]
    yield 'stack-draw',[M+'+',M+'+',B],[M,M,B,-1],[],[]
    yield 'same-paid',[J],['drink',J,'free',D1],[PP],[J]
    yield 'same-free',[J],['drink','free',J,D1],[PP],[J]
    yield 'full',[ 'BattleTrance+'],['SwiftPotion','BattleTrance','drink'],[PP,'SwiftPotion'],[]
    yield 'rage-tail',[J,'RageCard','Pillage'],[J,'RageCard','Pillage'],[],[]
    yield 'hell-fire',[H1,'InfernoCard'],[H1,'InfernoCard',0,0],[],[]
def execute(p,u,label,add,tokens,pots,need):
    args=[v for v in tokens if type(v)==str and v not in ['free','drink']+pots]
    for sd in domain('diagnostic'):
        inp=case(sd,'SHRINKER_BEETLE_WEAK',add)
        inp['control']['potions']=pots or ['EnergyPotion']
        f,=p(**inp)
        if label!='third-paid'and Counter(args+need if label[:4]!='same'else args)-Counter(c['kind']for c in f['board']['hand']):continue
        tape=[];frames=[f];ids=[]
        def do(i):
            nonlocal f
            tape.append(i);f,=p(actions=[i]);frames.append(f)
        for v in ([]if pots else ['EnergyPotion'])+tokens:
            if 'board'not in f:break
            b=f['board']
            if v==0:do(f['detail'].index('EndTurn'))
            elif v==-1:do(0)
            elif v in b['potions'] or v=='drink':
                pos=b['potions'].index(PP if v=='drink'else v)
                if label=='full'and v=='drink'and len(b['hand'])!=10:break
                do(next(i for i,t in enumerate(f['detail'])if t.startswith('DrinkPotion')and f'potion_slot: {pos}'in t))
                if v=='drink':
                    names=[q[0]for q in f['board']['choice']['options']]
                    if J not in names:break
                    do(names.index(J))
            else:
                options=playcard(f,J if v=='free'else v)
                if label.startswith('same'):
                    options=[i for i in options if bool(b['hand'][int(re.findall(r'\d+',f['detail'][i])[0])]['cost_modifiers'])==(v=='free')]
                if not options:break
                do(options[0])
        else:
            if label=='nested'and f['board']['enemies'][0]['hp']==frames[0]['board']['enemies'][0]['hp']:continue
            g=Game7(frames[0]);s=g.init
            for j,(f,i,nf)in enumerate(zip(frames[:-1],tape,frames[1:],strict=True)):
                menu=compare7(g,s,u,f);a=next(a for a in menu if menu[a]==i)
                y,c,w,d=edge7(g,s,a,u,f['board']['hp'],nf)
                if y:compare7(g,y,u,nf)
                ids.append([a,w,d,c]);s=y
            return dict(name=label,inp=inp,tape=tape,frames=frames,ids=ids)
    raise RuntimeError('fixture could not reach prefix')
def run(tag):
    pins();p=Probe('g3');out=[];errors=[]
    try:
        for args in risks():
            with worker7(tag)as u:
                try:
                    z=execute(p,u,*args);out.append(z);print(z['name'],z['ids'][-1])
                except Exception as e:
                    ctx=e.__traceback__.tb_next.tb_frame.f_locals
                    z=dict(name=args[0],error=traceback.format_exc()[-1500:],**{k:ctx[k]for k in ('inp','tape','frames','i','j','s','a')if k in ctx})
                    print(args[0],z.get('j'),z['error'][-230:]);errors.append(z)
    finally:p.close()
    save('risk/'+tag+'.gz',dict(ok=out,errors=errors))
if __name__=='__main__':run(sys.argv[1])
