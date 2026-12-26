"""A dependency profile on top of the frozen adapter. Never remove a gap wholesale."""
from drive4s import *
REG=[5,7,17,18,27,34]
PROFILE=set('Anger BattleTrance Unrelenting NeowsFury Stomp MoltenFist Headbutt Spite Rampage StoneArmor Hemokinesis BloodWall Breakthrough InfernoCard DingyDagger UltimateStrike SwordBoomerang RipAndTear Salvo FightMe ExpectAFight'.split())
ROSTER=set('Anger MoltenFist Stomp Spite Unrelenting Headbutt NeowsFury Rampage BattleTrance DingyDagger StoneArmor'.split())
TARGET={'joint.effects','joint.roster-effects','auto-play','roll'}
def assess(u,r,f):
    z,c,t=combo(f,u.ir)
    assert (z,t,extra(f))==(r['gaps'],r['unlock'],r['extra'])
    if not c or set(z)-TARGET:return 'deny','prior'
    g=Extended(f);s=g.init;foe=g.enemy;ks=Counter(v['kind']for v in f['deck'])
    rel=set(r['rels']);pot=set(r['pots']);extras=set(r['extra'])
    if z:
        if rel&{'GremlinHorn','RazorTooth','MiniatureCannon','OrnamentalFan','Permafrost'}or pot&{'Duplicator','LiquidMemories','SoldiersStew'}:return 'deny','listener'
        if 'joint.effects'in z:
            if not extras<=PROFILE or foe not in {0,4,7,18,19,100,101,102,103,104,110,112,124,125,126}:return 'deny','count-profile'
            if ks['Rampage']>1 or (ks['ExpectAFight']and ks['Anger']) or (ks['NeowsFury']and ks['RageCard']):return 'deny','alias-or-pending'
        if 'joint.roster-effects'in z and not (foe in (108,119) and extras<=ROSTER and not pot and not rel&{'LetterOpener','StrikeDummy'}):return 'deny','enemy-profile'
        if 'roll'in z:
            if foe not in (107,110) or not ks.keys()&{'SwordBoomerang','RipAndTear'}:return 'deny','recoil'
        if 'auto-play'in z:
            if not ks['StampedeCard']==1 or any(v['card_type']=='Attack'and not v['damage']for v in f['deck']):return 'deny','force'
            if u.call(g,'testforce',s)!=['1']:return 'deny','force-choice'
    assert u.call(g,'identity',s)==['combat-math/1/v0.113.0']
    check.compare(g,s,u,f)
    if not z:return 'base',''
    return ('joint'if len(z)>1 else {'roll':'volley','auto-play':'forced','joint.effects':'profile','joint.roster-effects':'roster'}[z[0]]),''
def census(tag):
    rows=table_rows();u=Engine(tag);hist=Counter()
    try:
        for (part,j,x),r in zip(openings(),rows,strict=True):
            assert r['entry']==x['r']['entry_key']and sha(raw(x['f']))==r['public']
            stage,why=assess(u,r,x['f'])
            r.update(stage=stage,why=why)
            hist[r['room'],stage]+=1
    finally:u.close()
    print(hist)
    put4s('scope-'+tag+'.gz',rows)
    return rows
def choose(rows):
    parent=[pick_old(i)['rank']for i in REG]
    ranks={r['rank']:r for r in rows};out=[];used=set()
    def add(r):
        assert r['stage']!='deny' and r['donor']not in used
        assert r['rank']in parent or not r['used']
        out.append(r);used.add(r['donor'])
    for k in parent:add(ranks[k])
    def join(part,stage,n):
        for _ in range(n):
            choices=[r for r in rows if not r['used']and r['part']==part and r['stage']==stage and r['donor']not in used]
            if not choices:return
            e=Counter(r['foe']for r in out[6:]);a=Counter(t for r in out[6:]for t in set(r['extra']))
            add(min(choices,key=lambda r:(r['room']!='Normal',e[r['foe']],min(a[t]for t in r['extra']),int(r['rank']))))
    for stage,n in [('volley',3),('forced',7),('joint',2),('profile',9),('roster',4)]:join('build',stage,n)
    for stage,n in [('volley',3),('profile',3),('roster',2)]:join('probe',stage,n)
    assert len(out)<=40
    return out
def register():
    rows=census('candidate');cases=choose(rows)
    for r in cases:print(r['rank'],r['part'][0],r['stage'],r['foe'],'+'.join(r['extra']))
    put4s('selected.gz',cases)
    plan=dict(tier='L+',at=now(),pilot=['T05','T07','T27'],reason='All three matched old path, FULL, value and menus; four controlled roots with 26 alternative classes. Largest quote 25.91ms; pilot tree 229904384 B. No quota filling or replacements.',
        intent='Count profile, forced attack and rolling death reactions, two encounter transfers. Repeat six legacy cases. Probe held to freeze.',config=[4,3,1400,12000,34000,16,36],
        n=len(cases),cases=hashfile(Z4s/'selected.gz'),candidate=hashfile(Z4s/'scope-candidate.gz'),code=hashfile(H4s/'scope4s.py'))
    put4s('plan.json',plan)
if __name__=='__main__':register()
