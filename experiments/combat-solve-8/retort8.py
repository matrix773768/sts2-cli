"""Reproduce the post-lock rejection and test a segregated rule change.
Never substitutes a supplemental record and never alters the frozen library."""
from timed8 import locked as selection8
from cohort8 import verify as verified8
from roll8 import *
import risk7
from build8 import cargo
from collections import Counter
from fractions import Fraction
import os
FIX='retort37'
ABILITY='JuggernautCard'
DRAW='ShrugItOff'
AREA='INKLETS_NORMAL'
def patch(blob):
    # A single normal draw after resolving a chance target. The fork itself
    # consumes one signal. Only permit the actual event contract checked here.
    begin=b'assert!(o.draw == 0 && z.x[FORK] == 0 && !o.turn);\n        z.x[FORK] = RANDOM_BLOCK;\n        o.draw = 1;'
    end=b'z.x[RETORT] = 0;\n                n.draw = 0'
    assert blob.count(begin)==blob.count(end)==1
    return blob.replace(begin,b'''assert!(z.x[FORK] == 0 && !o.turn);
        if o.draw != 0 {
            assert!((1..=64).contains(&a));
            assert_eq!(g.cards[((a-1)/4) as usize].kind, 7);
            assert_eq!((o.draw,z.x[RETORT]),(1,1));
        }
        z.x[FORK] = RANDOM_BLOCK;
        o.draw += 1;''').replace(end,b'''z.x[RETORT] = 0;
                n.draw = if z.won() {0} else {m.draw-1}''')
def bow_energy(blob):
    old=b'WAH_TOUCH8 | BOW_SMACK8 | WAH_BLAST8 => (),'
    assert blob.count(old)==1
    return blob.replace(old,b'''WAH_TOUCH8 | WAH_BLAST8 => (),
        BOW_SMACK8 => {
            // The lodged predicate is observed before damage and retrieval.
            if s.x[LODGED] == j as u8 + 1 { z.x[E] += 1; }
        },''')
def build():
    preflight()
    c=verified8();src=read(Z/f"build/{c['tag']}/meta.json")
    assert src['source']==libs()
    box=Z/'diagnostic'/FIX
    lib=box/'engine/combat-math-engine'
    for p in LIB.rglob('*'):
        if not p.is_file():continue
        assert p.suffix in {'.toml','.lock','.rs'}or p.name=='.gitattributes'
        save(lib/p.relative_to(LIB),patch(p.read_bytes())if p.name=='powers.rs'else bow_energy(p.read_bytes())if p.name=='actions.rs'else p.read_bytes())
    for k,h in src['driver'].items():
        assert hashfile(H/k)==h
        save(box/'experiments/combat-solve-8'/k,(H/k).read_bytes())
    target=box/'target'
    assert not target.exists()
    cargo(box/'experiments/combat-solve-8/driver','build',FIX,target)
    path=target/'release/combat-research.exe'
    binary=save('build/'+FIX+'/service.exe',path.read_bytes())
    assert binary!=src['binary']
    save('build/'+FIX+'/meta.json',dict(binary=binary,parent=src['binary'],seal=hashfile(Z/'freeze.json'),
       observer=hashfile(H/'retort8.py'),modified=hashfile(lib/'src/powers.rs'),bow=hashfile(lib/'src/actions.rs')))
    print(binary,timestamp())
def arrange(p,area,lv,source,last,used):
    for seed in risk7.domain('diagnostic'):
        if (area,seed)in used:continue
        add=([ABILITY] if source=='deck'else[])+([DRAW+lv] if last==DRAW else[])
        req=risk7.case(seed,area,add)
        req['control']['potions']=[PP]if source=='grant'else[]
        f,=p(**req);tape=[];frames=[f]
        if not risk7.playcard(f,last):continue
        def send(i):
            nonlocal f
            tape.append(i);f,=p(actions=[i]);frames.append(f)
        if source=='grant':
            send(next(i for i,name in enumerate(f['detail'])if name.startswith('DrinkPotion')))
            names=[row[0]for row in f['board']['choice']['options']]
            if ABILITY not in names:continue
            send(names.index(ABILITY))
        if source!='bare':
            options=risk7.playcard(f,ABILITY)
            if not options:continue
            send(options[0])
        options=risk7.playcard(f,last)
        if not options:continue
        send(options[0])
        if 'board'not in f:continue
        x=frames[-2]['board'];y=frames[-1]['board']
        if not y['block']or (last==DRAW and len(x['hand'])!=len(y['hand'])):continue
        hits=[i for i,(a,b)in enumerate(zip(x['enemies'],y['enemies']))if a['hp']!=b['hp']or a['block']!=b['block']]
        if (source!='bare')!=bool(hits):continue
        used.add((area,seed))
        return dict(area=area,level=lv,source=source,last=last,request=req,tape=tape,frames=frames,hits=hits,
            overlap=bool(source!='bare' and area==AREA and last==DRAW),armor=y['block'])
    raise AssertionError((area,lv,source,last))
def fixtures():
    preflight();bind8();p=Probe('g3');used=set();out=[]
    try:
        for src,where,last,copies in [('grant',AREA,DRAW,3),('deck',AREA,DRAW,3),
                     ('deck','SHRINKER_BEETLE_WEAK',DRAW,2),('bare',AREA,DRAW,1),
                     ('deck',AREA,'DefendIronclad',2)]:
            for lv in (('','+')if last==DRAW else ('',)):
                for _ in range(copies):
                    v=arrange(p,where,lv,src,last,used)
                    assert p(**v['request'],actions=v['tape'])==v['frames']
                    out.append(v)
                print(src,where,last,lv,len(out),timestamp())
    finally:p.close()
    save('fixture/retort37.gz',out)
def differential(tag,label):
    preflight();bind8()
    cases=read(Z/'fixture/retort37.gz')
    proof=[]
    for j,v in enumerate(cases):
        data=v['frames'];res=dict(j=j,expected=v['overlap'],fired=v['hits'],source=v['source'],label=v['last']+v['level'],edges=[])
        g=Game8(data[0]);s=g.init
        with worker8(tag)as u:
            pos=-1
            try:
                for pos,(x,y,i)in enumerate(zip(data[:-1],data[1:],v['tape'],strict=True)):
                    menu=compare8(g,s,u,x);a=next(k for k,h in menu.items()if h==i)
                    if pos==len(v['tape'])-1:
                        res.update(action=a,prior=list(map(str,s)),installed=s[159],targets=len(x['board']['enemies']))
                    s,pay,w,d=edge8(g,s,a,u,x['board']['hp'],y)
                    assert s and 0<w<=d and pay==sum(max(0,l-r) for l,r in y['paid'])
                    compare8(g,s,u,y)
                    res['edges'].append([a,pay,w,d])
                res.update(status='pass')
            except Exception:
                res.update(status='closed'if u.p.poll()is not None else'other',error=traceback.format_exc()[-1640:],step=pos)
        proof.append(res)
        print(j,v['source'],v['last'],v['overlap'],res['status'],len(res['edges']),res.get('installed'),flush=True)
    save('proof/'+label+'.gz',dict(tag=tag,rows=proof))
    for v,t in zip(cases,proof):
        if tag!=FIX and v['overlap']:
            assert t['status']=='closed'and t['step']==len(v['tape'])-1 and t['installed']==6
        else:assert t['status']=='pass'
def fault():
    tag,a,rows,order=selection8('balance')
    bind8()
    i=3446;r=order[i];assert r['rank']=='5786'and key(r)==rows[i]['key']
    x=actual([r])[r['entry']]
    f=x['f'];g=Game8(restored(r,f));s=g.init
    prior=read(Z/f'paired/balance/{i}.gz')['results'][a]
    assert not prior['quotes']and not prior['tape']and '101'in prior['error']
    with worker8(tag)as u:
        try:quote(g,s,u,a,0)
        except ValueError as err:assert u.p.poll()==101 and 'dispatch'in str(err)
        else:raise AssertionError('expected the frozen failure')
    p=Life();cold=Probe('g3')
    try:
        with worker8(FIX)as u:
            z=drive(p,x['request'],u,a,quote,fast=False)
            assert not z.get('error'),str(z.get('error'))[:260]
            receipt(cold,x,z)
            assert z['bills']==z['paid'] and not z['off']
            print(r['rank'],'development only',z['quotes'][0]['path'],z['loss'],z['death'],len(z['tape']))
            save('backtrack/retort37.gz',dict(key=key(r),tag=FIX,trial=z,prior=sha(raw(prior))))
    finally:p.close();cold.close()
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    elif sys.argv[1]=='fixture':fixtures()
    elif sys.argv[1]=='diff':differential(*sys.argv[2:])
    elif sys.argv[1]=='fault':fault()
    else:raise ValueError
