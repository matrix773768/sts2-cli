"""Separate Act II compact experiment. Train/tune on no physical panel."""
from repair12 import *
from functools import lru_cache
import copy
ROSTERS={('Tunneler',):207,('Chomper',)*2:208,('Exoskeleton',)*3:209,('Exoskeleton',)*4:209}
FAMILIES={'TUNNELER_WEAK','CHOMPERS_NORMAL','EXOSKELETONS_NORMAL','EXOSKELETONS_WEAK'}
def src():
    r=corrected()
    r['engine/hive12.rs']=(HOME/'hive12.rs').read_text()
    r['engine/lib.rs']+='\nmod hive12;pub(crate) use hive12::*;\n'
    def adjust(k,f,g):
        file='engine/'+k+'.rs'
        r[file]=once(r[file],f,g)
    # A Horn draw triggered by the kill completes before Pillage checks
    # for its first non-attack. Both draws precede the attack's discard.
    adjust('actions','matches!(c.kind, CINDER | 19)','matches!(c.kind, CINDER | 19 | PILLAGE)')
    adjust('forced','0 | 2 | 5 | 12 | 13 | 14 | 19 | 42 | 48));','0 | 2 | 5 | 12 | 13 | 14 | 19 | 42 | 48 | PILLAGE));')
    adjust('forced','        } else if kind == CINDER && s.h != 0 {','''        } else if kind==PILLAGE {
            let (next,law)=prefix_run(g,s,k,verify);
            parts.push((n,next,law))
        } else if kind == CINDER && s.h != 0 {''')
    adjust('enemies','        FALLS=>falls(s),','        TUNNEL|CLAMPS|EXO=>hive_attack(i,s,j),\n        FALLS=>falls(s),')
    adjust('enemies','        FALLS=>eruption(y,m),','        TUNNEL|CLAMPS|EXO=>hive_step(g,t,s.x[PH],m),\n        FALLS=>eruption(y,m),')
    adjust('enemies','        y[loc(SHIELD, j)] = 0;\n        y[loc(VUL, j)]',
           '        if !(g.enemy==TUNNEL && j==0 && y[PH]==2){y[loc(SHIELD,j)]=0;}\n        y[loc(VUL, j)]')
    adjust('enemies','    if g.enemy == INK && !t.won() {','    if g.enemy==EXO && !t.won(){hive_queue(t)}\n    if g.enemy == INK && !t.won() {')
    adjust('health','        if reaction > 0 {\n            o.state.x[loc(SHIELD, j)] = 0',
           '        if reaction > 0 && g.enemy!=TUNNEL {\n            o.state.x[loc(SHIELD, j)] = 0')
    adjust('position','        let (paid, shield) = absorb(255, self.x[loc(SHIELD, j)], n);',
           '''        let n=if self.x[ROOM]==EXO{n.min(9)}else{n};
        let (paid, shield) = absorb(255, self.x[loc(SHIELD, j)], n);
        if self.x[ROOM]==TUNNEL && j==0 && self.x[PH]==2 && self.x[SHIELD]>0 && shield==0{
            self.x[PH]=3;
        }''')
    adjust('chance','        BROOD => spawn_mass(g, m, verify),','        HIVE_ROLL=>hive_product(g,m,verify),\n        BROOD => spawn_mass(g, m, verify),')
    adjust('enemies','    y[E] += y[BONUS_ENERGY];','''    y[E] += y[BONUS_ENERGY];
    if matches!(g.enemy,TUNNEL|CLAMPS|EXO) {hive_energy(y)}''')
    return r
def service2(tag):
    f=e.rules11.build
    types.FunctionType(f.__code__,dict(vars(e.rules11),verify=verify,revise=src,save=save,OUT=OUT))(tag)
def public_skill_copies(probe,request,board):
    # The original history records one entry per physical command. Duplicate
    # copies have no second command, but Duplication was public before play.
    import re
    seq=request['prefix']
    past=probe(seed=request['seed'],prefix=[],init=True,actions=seq)
    assert len(past)==len(seq)+1 and past[-1]['board']==board
    copies=0
    for f,j in zip(past[:-1],seq,strict=True):
        b=f.get('board')
        if b is None or 'TuningFork'not in dict(b['relics']):continue
        match=re.match(r'PlayCard \{ hand_idx: (\d+),',f['detail'][j])
        if match and b['hand'][int(match[1])]['card_type']=='Skill':
            copies+=int(dict(b['powers']).get('Duplication',0)>0)
    return copies
def observe(lab):
    base=lab.p
    def public(**req):
        result=base(**req)
        if req.get('init')and req.get('history'):
            f,=result
            b=f['board']
            if 'TuningFork'in dict(b['relics']) and w.math5.ids(b)in ROSTERS:
                with closing(api.pv.g.Probe('g3'))as p:
                    f['copied_skills']=public_skill_copies(p,req,b)
        return result
    lab.p=public
    return lab
def game2(f):
    b=f['board']
    ids=w.math5.ids(b)
    if ids not in ROSTERS:return schema(f)
    g=w.Game8(f)
    assert g.enemy==ROSTERS[ids]and g.x[377:384]==[0]*7
    g.x[120:122]=[b['hp'],b['max_hp']]
    g.x[377]=g.enemy
    assert b['max_energy']==3
    g.x[18]=b['energy']
    if 'PaelsFlesh'in g.rel:g.x[382]=1
    if 'TuningFork'in g.rel:g.x[173]=1+(f['prior_skills']+f['copied_skills'])%10
    if g.enemy==208 and (33,0)not in g.tags:
        assert len(g.data)<16 and not(g.gen or g.pp or g.razor)
        v=(33,0,0,0,0,0)
        g.data.append(v);g.tags.append(v[:2]);g.names.append('Dazed')
        g.code[1]+=1;g.code.extend(v)
        if g.touch:
            assert len(g.data)<16
            g.free_at=len(g.data)
    for j,mon in enumerate(b['enemies']):
        p=dict(mon['powers'])
        g.x[111+j]=p.get('Strength',0)
        g.x[9+j if j<3 else 60]=p.get('Weak',0)
        g.x[6+j if j<3 else 59]=p.get('Vulnerable',0)
        if g.enemy==209:g.x[378+j]={'MultiAttack':0,'Attack':1,'Buff':2}[mon['intent']]
    assert all(0<=k<=255 for k in g.x)
    g.init=(*g.init[:3],*g.x)
    g.start=(*g.start[:3],*g.x)
    return g
def view2(g,s,b):
    x=s[3:];p=x[12]
    assert x[377]==g.enemy==ROSTERS[w.math5.ids(b)]
    for j,v in enumerate(b['enemies']):
        assert v['hp']==x[j if j<3 else 57]
        if not v['hp']:continue
        assert v['block']==x[3+j if j<3 else 58]
        shack=7*((x[301]>>j)&1)
        strength=x[111+j]-x[128+j]
        weak=x[9+j if j<3 else 60];vul=x[6+j if j<3 else 59]
        fields=dict(Vulnerable=vul,Weak=weak,Strength=strength,ManglePower=x[128+j]-shack,
            ShacklingPotion=shack,Shrink=x[297+j],Demise=x[191+j])
        if g.enemy==207:
            fields['Burrowed']=int(p==2)
            kind,base,hits=[('Attack',15,1),('Buff',0,0),('Attack',28,1),('Stun',0,0)][p]
        elif g.enemy==208:
            kind,base,hits=('MultiAttack',9,2)if p==j else ('StatusCard',0,0)
        else:
            fields['HardToKill']=9
            kind,base,hits=[('MultiAttack',1,4),('Attack',9,1),('Buff',0,0)][x[378+j]]
        assert dict(v['powers'])=={k:n for k,n in fields.items()if n},(v,fields)
        assert v['intent']==kind,(v,kind)
        a=max(0,base+strength)*(3 if weak else 4)*(3 if x[16]else 2)*(7 if x[297+j]else 10)
        attack=[a//(160 if x[150]and vul else 80),hits]if hits else None
        assert v['attack']==attack,(v,attack)
@lru_cache(maxsize=1)
def prepare(tag):
    compact.RULEDIR=OUT/tag
    compact.install();mapping.install_mapping()
    w.math5.FOES.update(ROSTERS)
    w.extend_ss.EASY.update(ROSTERS.values())
    import bosswatch
    oldview=bosswatch.checked
    def check(wire,g,s,b):
        if g.enemy in ROSTERS.values():
            view2(g,s,b)
            g=copy.copy(g);g.hp=[]
            return g,dict(b,enemies=[])
        return oldview(wire,g,s,b)
    bosswatch.checked=check
    ctx=opening.__globals__
    ctx['game']=game2
    oldblocks=ctx['blocks']
    def compatible(f,u):
        z=oldblocks(f,u)
        if w.math5.ids(f['board']) in ROSTERS:
            b=f['board'];rel=dict(b['relics'])
            z-={'projection.198','projection.166'}
            for name in ('ToyBox','YummyCookie','Driftwood','ArchaicTooth','NutritiousSoup','PaelsClaw','PaelsFlesh'):
                z.discard('relic.'+name)
            if 'VeryHotCocoa'in rel and b['turn']==1 and b['max_energy']==3 and 7<=b['energy']<=10:
                z-={'relic.VeryHotCocoa','resources'}
        return z
    ctx['blocks']=compatible
def cases():
    pool=api.cohort('dev',192)
    for c in ('2Weak','2Normal'):
        for j,pair in enumerate(pool[c][:192]):
            i,k=pair
            d=api.pv.get(f'p2/dev/{i:04}.gz')['world']['ov_fights'][k]
            if d['enc']in FAMILIES:yield c,j,pair,d['enc']
def survey(tag,label):
    prepare(tag)
    stats=Counter();records=[]
    with closing(observe(Compact()))as lab:
        for c,j,pair,enc in cases():
            guard()
            req,_=oldmath.sample('dev',*pair)
            f,=lab.p(**req,init=True,history=True)
            bars,g=opening(f,lab.u)
            stats[enc,bars[0]if bars else 'ready']+=1
            records.append(dict(cell=c,j=j,enc=enc,bars=bars,pair=pair,entry=sha(raw(f))))
    info('survey',len(records),stats.most_common(22),save('hive/'+label+'.json',dict(tag=tag,records=records)))
def compact_dev(tag,label,source):
    prepare(tag)
    ready=[v for v in get('hive/'+source+'.json')['records']if not v['bars']]
    info('ready',len(ready))
    with closing(observe(Trial()))as lab,closing(api.pv.Verify())as u:
        lab.path=OUT/tag/'tree.exe'
        for r in ready:
            guard()
            c,j=r['cell'],r['j']
            request,_=oldmath.sample('dev',*r['pair'])
            v=api.pv.from_p2(u.probe,'dev',r['pair'])
            assert request==api.hdr(v['prefix'])
            key=f'hive/{label}/{c}-{j}.gz'
            if (OUT/key).exists():continue
            a=lab.play(request)
            if not a.get('failed') and 'math'in a:info(c,j,r['enc'],a['math']['settled'])
            else:info(c,j,r['enc'],a.get('failed'),a.get('trace','')[-380:])
            save(key,orjson.dumps(a))
if __name__=='__main__':
    verify()
    {'service':service2,'survey':survey,'pilot':compact_dev}[sys.argv[1]](*sys.argv[2:])
