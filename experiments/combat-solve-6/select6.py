from lead6 import *
SRC={'generation.attack','potion.AttackPotion','pair.codec'}
def barriers(r,f):
    b=f['board'];rels=set(r['rels']);cards=set(r['extra']);pots=set(r['pots'])
    why=set()
    def deny(cond,k):
        if cond:why.add(k)
    deny(r['extra'].count('InfernalBlade')+r['pots'].count('AttackPotion')!=1,'second.live')
    deny('RazorTooth'in rels,'upgrade.storage')
    deny('Rampage'in cards or 'Claw'in cards,'growth.second')
    deny(cards&{'StampedeCard','Havoc','Cascade'},'force.choice')
    deny(cards&{'OneTwoPunchCard','ExpectAFight','Armaments','SculptingStrike'}or pots&{'Duplicator','LiquidMemories','SoldiersStew'}or any(['Spiral',1]in c['enchantments']for c in f['deck']),'price.repeat')
    deny('GremlinHorn'in rels and len(b['enemies'])>1,'kill.draw')
    deny('JossPaper'in rels or cards&{'DrumOfBattleCard','FeelNoPainCard','DarkEmbraceCard'},'exhaust.listen')
    deny(cards&{'TrueGrit','Brand','Cinder','SecondWind','BurningPact','FiendFire','DaggerThrow'} or 'Ashwater'in pots,'exhaust.howl')
    deny('TuningFork'in rels,'skill.trigger')
    deny('CentennialPuzzle'in rels,'self.puzzle')
    deny('ViciousCard'in cards,'draw.weak')
    deny('HowlFromBeyond'in cards,'howl.reenter')
    deny(cards&{'RageCard'} or 'OrnamentalFan'in rels,'block.fold')
    deny(r['foe'] in (105,113,128),'random.reaction')
    deny(r['foe'] in (111,118),'random.summon')
    deny(r['foe'] in (115,116),'injury.grip')
    deny(r['foe']==107,'injury.aura')
    deny(r['foe']==109,'injury.raid')
    deny(r['foe']==119,'random.skittish')
    deny(r['foe']in (117,129),'damage.fork')
    deny('NeowsFury'in cards and ('Pillage'in cards or 'AttackPotion'in pots),'recall.surplus')
    deny('StrikeDummy'in rels or 'MiniatureCannon'in rels,'fold.additive')
    deny('InfernoCard'in cards,'fire.death')
    deny('PaperPhrog'in rels or 'CrueltyCard'in cards,'fold.vul')
    # Inventory re-checked against the actual active table by the adapter.
    return sorted(why)
def select():
    rows=relevant();data=actual(rows);history=panel()
    known={r['donor']for r in history}
    choices=[];opts=[];reasons=Counter()
    for r in rows:
        f=data[r['entry']]['f'];z=barriers(r,f)
        if z:reasons.update(z);continue
        target='B'if 'InfernalBlade'in r['extra']else 'P'
        hand=[c['kind']for c in f['board']['hand']]
        opts.append(dict(r,src=target,inhand='InfernalBlade'in hand,pair=len(r['pots'])==2,up=any(c['kind']=='InfernalBlade'and c['level']for c in f['deck'])))
    print(len(opts),reasons,Counter((r['src'],r['part'],r['pair'])for r in opts))
    seen=Counter()
    def add(r,role,t):
        choices.append(dict(rank=r['rank'],key=sha(raw([r['entry'],r['donor']])),role=role,target=t))
        seen[r['foe']]+=1;known.add(r['donor'])
        print(len(choices),role,t,r['part'],r['room'],r['foe'],r.get('inhand'),r.get('up'),r['extra'],r['pots'])
    for tag in ('S22','S35','S02','S09'):add(history[int(tag[1:])-1],'reg',tag)
    for part,n in [('build',16),('probe',8)]:
        for j in range(n):
            ok=[r for r in opts if r['part']==part and not r['used']and r['donor']not in known]
            if not ok:break
            target='PB'[j%2]
            r=min(ok,key=lambda r:(r['src']!=target,not r['pair']if j<2 else False,not r['inhand'] if target=='B'else False,not r['up']if j==3 else False,seen[r['foe']],r['room']!='Normal',int(r['rank'])))
            add(r,'transfer'if part=='probe'else 'dev',r['src'])
    assert len(choices)>=24 and sum(r['role']=='transfer'for r in choices)>=6
    save('cases.gz',choices)
    save('pilot.json',dict(at=now(),tier='L+',plan=hashfile(H/'select6.py'),selection=hashfile(Z/'cases.gz'),lead=hashfile(Z/'lead.gz'),n=len(choices),basis='33/33 attack outcomes seen in both sources. Prepare direct + optional, one live instance. 18 powers have four missing handlers, skills recurse into Blade and autoplay, colorless has cross-pool dependencies.'))
def cases():
    rows={r['rank']:r for r in parent6()}
    a=read(Z/'cases.gz')
    assert hashfile(Z/'cases.gz')==read(Z/'pilot.json')['selection']
    sub=[dict(rows[v['rank']],**v,case=f'G{i:02d}')for i,v in enumerate(a,1)]
    assert len(set(r['donor']for r in sub))==len(sub)
    return sub
if __name__=='__main__':select()
