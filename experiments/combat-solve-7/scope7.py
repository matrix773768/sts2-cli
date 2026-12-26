"""Entry capability proof for the signed panel only. No solver fallbacks."""
from wire7 import *
def barriers7(r,f,prior):
    b=f['board'];pots=b['potions'];p=set(pots);rel=set(dict(b['relics']))
    cards={c['kind']for c in f['deck']};foe=r['foe'];n=len(b['enemies'])
    pp=PP in p;names=cards.intersection(family)
    if not pp and not names:return prior['blocks']
    # Remove only superseded axes. Evaluate active hooks even on intersections.
    why=set(prior['blocks'])-A
    if pp:why-={'potion.PowerPotion','pair.codec'}
    def deny(t,k):
        if t:why.add(k)
    deny(prev.veto(r),'top.extract')
    deny('RazorTooth'in rel,'upgrade.overlay')
    deny('Duplicator'in p or cards&{'Cascade','Armaments','Havoc','OneTwoPunchCard'}or any(['Spiral',1]in c['enchantments'] for c in f['deck']),'replay.identity')
    deny('InfernalBlade'in cards or ATT in p or pots.count(PP)>1,'second.live')
    deny(pp and any(k not in math5.POT_CODE for k in pots),'pair.primitive')
    if pp:
        deny(p&{'LiquidMemories','Ashwater','DropletOfPrecognition','SoldiersStew'},'second.grant')
        deny('VulnerablePotion'in p or cards&{'Shockwave','Tremble'},'vicious.nonattack')
        deny('ViciousCard'in cards or 'StampedeCard'in cards,'stacked.auto')
        deny('InfernoCard'in cards,'self.loss.sequence')
        deny('Clash'in cards,'auto.legal')
        deny(cards&{'NeowsFury','ExpectAFight','SculptingStrike','Equilibrium','DaggerThrow'},'grant.recall')
        deny(cards&{'Unrelenting','Stomp'},'clone.modifier')
        deny(cards&{'BodySlam','PactsEnd','SwordBoomerang','Whirlwind','EvilEye'},'stampede.target')
        deny(cards&{'Brand','BloodWall','Offering','Bloodletting','Breakthrough','Hemokinesis'},'self.interrupt')
        deny('Vambrace'in rel or 'HornCleat'in rel or 'SparklingRouge'in rel,'start.block')
        deny(foe in {110,111,113,114,117,118,126,128,129},'auto.spawn')
        deny('CentennialPuzzle'in rel,'start.puzzle')
        deny(foe==18,'fraction.double')
        deny(n>1 and cards&{'Thunderclap','IronWave'},'retort.intent')
    if pp or 'DarkEmbraceCard'in cards:
        deny('Ashwater'in p or cards&{'TrueGrit','FiendFire','SecondWind','Cinder','HowlFromBeyond'},'exhaust.sweep')
        deny('JossPaper'in rel and 'HellraiserCard'in cards,'order.draw')
    if pp or 'HellraiserCard'in cards:
        deny(cards&{'PommelStrike','Pillage','HowlFromBeyond','UltimateStrike'},'strike.recursive')
        deny(foe==105,'strike.reflection')
        deny(n>=3,'limit.strikeTickets')
        deny(foe in (115,116,113,117,128,129)or 'GremlinHorn'in rel,'strike.kill')
        deny('CentennialPuzzle'in rel or 'StampedeCard'in cards,'draw.resume')
        deny('Sown'in {k for c in f['deck']for k,v in c['enchantments']},'strike.modifier')
    if pp or 'JugglingCard'in cards:
        deny(cards&{'DaggerThrow','Pillage','Headbutt','PommelStrike','Cinder','SwordBoomerang','NeowsFury','Thrash','ViciousCard'}or 'CentennialPuzzle'in rel,'clone.suspend')
        deny(cards&{'Rampage','Claw','SculptingStrike'},'clone.instance')
        deny('StampedeCard'in cards,'clone.end')
    if pp or 'AggressionCard'in cards:
        deny(cards&{'Rampage','Claw','SculptingStrike'},'upgrade.instance')
        deny(cards&{'InfernoCard','RageCard'}and cards&{'Headbutt','Cinder'},'upgrade.observer')
    if pp or 'JuggernautCard'in cards:
        deny(n>1 and bool(cards&{'RageCard','IronWave','FeelNoPainCard'}or rel&{'OrnamentalFan','Gorget','Orichalcum','RippleBasin'}),'retort.continuation')
        deny(foe in (109,110,111,113,117,118,128,129),'retort.death')
        deny(cards&{'Headbutt','NeowsFury','DaggerThrow'}and 'RageCard'in cards,'rage.choice')
    return sorted(why)
def admit(r,f,prior,u):
    assert prior['key']==sha(raw([r['entry'],r['donor']]))and r['public']==sha(raw(f))
    b=barriers7(r,f,prior)
    if b:return b,None
    try:g=Game7(f)
    except OverflowError:return ['limit.table'],None
    except wide1.EXCEPTIONS as e:
        if prior['passed']:raise
        last=traceback.extract_tb(e.__traceback__)[-1]
        return ['bind.'+last.name+'.'+str(last.lineno)],None
    if g.pp:
        if u.call(g,'testforce',g.init)!=['1']:return ['stampede.force'],None
        poolcheck(u,g)
    if g.gen:fullpool(u,g)
    compare7(g,g.init,u,f)
    return [],g
def scan(tag):
    if tag=='b1':
        from lock7 import locked
        locked()
    pins();bind7()
    old=read(Z6/'release.gz');base=read(Z6/'scan.gz')
    out=[];counts=Counter()
    with worker7(tag)as u:
        for (r,f),v,prior in zip(stream(),old,base,strict=True):
            assert v['key']==prior['key']and r['rank']==prior['rank']
            nm=sorted(set(family)&{c['kind']for c in f['deck']})
            pp=PP in f['board']['potions']
            row=dict(rank=r['rank'],key=v['key'],old=v['passed'],room=r['room'],names=nm,pp=pp,pair='pair.codec'in v['blocks'],previous=v['blocks'])
            out.append(row)
            t=clock2(u)
            b,g=admit(r,f,v,u);row.update(blocks=b,static=bool(g))
            if not g:continue
            menu=compare7(g,g.init,u,f)
            q,m=u.plan(g,g.init,1)
            row.update(menu=sha(raw(sorted(menu.items()))),legal=len(menu),classes=len(g.data),quote=q,reps=len(m),**cost2(t,clock2(u)))
            if 'path'not in q:row['blocks']=['no.quote'];continue
            assert q['path'][0]in menu
            if v['passed']:
                assert row['menu']==prior['menu']
                delta=[k for k in q if k!='ns'and q[k]!=prior['quote'][k]]
                if delta:row.update(delta=delta)
            counts[r['room'],v['passed'],pp]+=1
    assert len(out)==8192
    print(counts,Counter(k for r in out for k in r.get('delta',[])))
    print('new blocks',Counter(k for r in out if set(r['previous'])<=group for k in r['blocks']))
    print('selected',[(r['case'],z['blocks'])for r in chosen7()for z in out if r['rank']==z['rank']and z['blocks']])
    save('scan/'+tag+'.gz',out)
if __name__=='__main__':scan(sys.argv[1])
