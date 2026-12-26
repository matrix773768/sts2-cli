from chainqa5 import *
import choose5
def new_set():return ['BurningPact',*KINDS[79:87],*KINDS[93:96],KINDS[97]]
def rocks(n):
    seq=iter(itertools.islice(masters('development'),1710,10400))
    for j in range(n):
        for enc in [IDS[0],IDS[4],IDS[7],'FUZZY_WURM_CRAWLER_WEAK','SHRINKER_BEETLE_WEAK']:
            for main in [['ColossusCard','Taunt','Uppercut'],['OneTwoPunchCard','Peck','Unrelenting'],['OneTwoPunchCard','TwinStrike','IronWave'],['PrimalForce','ShrugItOff','TwinStrike'],['DrumOfBattleCard','BurningPact','TrueGrit'],['DrumOfBattleCard','SecondWind','BattleTrance']]:
                yield main[0],dict(seed=seed(next(seq),0,0),init=True,control=dict(enc=enc,add=[[k,j%2]for k in main]))
def press(name,n,g,s,v,k,a,rng):
    if n%3==1:return a
    for w in v:
        if 0<w<=64 and 93<=g.tags[(w-1)//4][0]<=95:return w
    if 'DrumOfBattleCard'==name:
        for w in v:
            if 65<=w<=80 and g.tags[w-65][0]==97:return w
            if 0<w<=64 and g.tags[(w-1)//4][0]in (77,84,85):return w
    return a
def suite(ver,tag,n):
    p=Probe('g3');m=Machine(ver);rng=random.Random(45234)
    kind='SkillPotion';cards=choose5.static_cards(kind)
    seeds=iter(itertools.islice(masters('development'),1650,14100))
    total=0;hits=Counter();bad=Counter();steps=0
    for j in range(n):
        for enc in [19913,IDS[7],'FUZZY_WURM_CRAWLER_WEAK','SHRINKER_BEETLE_WEAK']:
            mode='forge'if enc==19913 else ''
            if enc==19913:inp=prefix(enc)
            else:
                ctrl=dict(enc=enc,add=[],potions=[kind])
                if enc=='SHRINKER_BEETLE_WEAK'and j%2:
                    mode='forge';ctrl.update(upgrade=[2,3],add=[['ShrugItOff',0],['Tremble',0],['Peck',0],['Unrelenting',0]],potions=['BlessingOfTheForge',kind])
                inp=dict(seed=seed(next(seeds),0,0),init=True,control=ctrl)
            root,row=choose5.begin(p,inp,kind,mode)
            opts=set(row['names'])&set(new_set());key=next(iter(sorted(opts,key=lambda k:(hits[k],k))),'Skip')
            if key=='Skip':continue
            hits[key]+=1
            def decide(g,s,m,v,idx):
                return (next((x for x in v if x in [88,89,90]),rng.choice(v))if j%7 else rng.choice(v)),None
            z=dict(root=row,inp=inp,mode=mode)
            try:
                f=choose5.commit(p,m,root,row,kind,cards,key)
                w=choose5.finish(p,m,f,decide)
                steps+=len(w['tape']);z.update(run=w)
            except (ValueError,KeyError,IndexError,AssertionError)as e:
                er=traceback.extract_tb(e.__traceback__)[-1];nm=f'{enc}/{key}/{er.name}/{er.lineno}';bad[nm]+=1
                z.update(error=nm,detail=str(e)[:1660],line=er.line)
                if sum(bad.values())<=3:print(total,nm,str(e)[:100],flush=True)
            store(f'generated/tests/{tag}/{total:05}.gz',z)
            total+=1
        if j%100==0:print(j,total,sum(bad.values()),now(),flush=True)
    p.close();m.close()
    store(f'generated/tests/{tag}.json',dict(backend=ver,total=total,n=n,at=now(),counts=hits,bad=bad,steps=steps))
    print(total,steps,len(hits),bad,now(),flush=True)
if __name__=='__main__':
    ver,tag,n=sys.argv[2:]
    if sys.argv[1]=='test':exercise(ver,tag,itertools.chain(rocks(int(n)),reactive(2),regA(1)),press)
    if sys.argv[1]=='gen':suite(ver,tag,int(n))
