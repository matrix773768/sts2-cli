"""Held-constant live action search, controlled substitutions in the prediction layers."""
from bench import *
import instrument,sea
from swap import CELLS,truth,M
BASE_DIR=W/'mechanism'
MODES='D21,D20,D11,D10,D00,F00,N00,H00,C00'
def once(s,b,r):
    assert s.count(b)==1,b
    return s.replace(b,r)
def source():
    lock=read(OLD/'LOCK-DUAL.json')['sha256']
    def read0(part):
        p=P/(part+'.rs')
        assert digest(p)==lock[p.relative_to(R.parent).as_posix()]
        return p.read_text('utf8')
    main=read0('duo')
    surface=read0('surface')
    act=read0('pair_act')
    # Generate the public current menu unchanged. Set a static conversion rate
    # only while constructing hypothetical future hands.
    main=once(main,'fn gen(h:Bag,','fn gen(frozen:bool,h:Bag,')
    main=once(main,'gen(h,b,reveal,out)','gen(frozen,h,b,reveal,out)')
    main=once(main,'if h[j]<=x.used[j]','if (frozen && j==8) || h[j]<=x.used[j]')
    main=once(main,'if j==2{b.v','if !frozen && j==2{b.v')
    main=once(main,'struct Alloc{','struct Alloc{\n    frozen:bool,')
    main=once(main,'gen(s.h,Point','gen(self.frozen,s.h,Point')
    act=once(act,"b'D'|b'M'","b'D'|b'M'|b'F'|b'H'|b'C'|b'N'")
    act=once(act,'menus:Alloc,rules:Rules,','menus:Alloc,projected:Alloc,rules:Rules,')
    act=once(act,'        act\n','''        act.projected.frozen=matches!(tag[0],b'F'|b'H'|b'N');
        act
''')
    act=once(act,'if depth==0{return self.far','''if self.arm=="C00"{return 0.5*(g.hp[0]as f64+g.hp[1]as f64)}
        if depth==0{return self.far''')
    surface=once(surface,'        for &(h,_,w)in self.rules.deal(f,rest(self.rules.a,f,EMPTY)).iter(){','''        let mut total=0.;
        let mut used=0;
        for &(h,_,w)in self.rules.deal(f,rest(self.rules.a,f,EMPTY)).iter(){
            let w=if self.arm=="N00"{
                total+=w;
                let first=used;
                while used<12 && (used as f64+0.5)/12.<=total{used+=1}
                if used==first{continue}
                (used-first)as f64/12.
            }else{w};''')
    surface=once(surface,'            for &opt in self.menus.options(s,false).iter(){','''            let menu=if self.projected.frozen{self.projected.options(s,false)}else{self.menus.options(s,false)};
            let best=if self.arm=="H00"{menu.iter().map(|p|p.guard).max().unwrap()}else{0};
            for mut opt in menu.iter().copied(){
                opt.guard=opt.guard.max(best);''')
    surface=once(surface,'        assert_eq!(out[0],0.);','''        if self.arm=="N00"{assert_eq!(used,12)}
        assert_eq!(out[0],0.);''')
    for k,v in [('surface',surface),('pair_act',act),('plan',read0('plan')),('fast',read0('fast')),('pair_score',read0('pair_score'))]:
        main=once(main,f'include!("{k}.rs");',v)
    return main
def build():
    safe();BASE_DIR.mkdir(exist_ok=True)
    f=BASE_DIR/'probe.rs';raw=source().encode()
    if not f.exists():f.write_bytes(raw)
    assert f.read_bytes()==raw
    text=inspect.getsource(instrument.build)
    text=once(text,'exe=W/','exe=BASE_DIR/')
    env=dict(vars(instrument),ready=safe,W=A,BASE_DIR=BASE_DIR)
    exec(text,env)
    if not(BASE_DIR/'probe.exe').exists():env['build']('probe',f)
    stamp('LOCK-RETURN',dict(cells=CELLS,methods=MODES,order='RETURN.md. All cells diagnostic, no new claim of blind testing.'),
        [DOC/'RETURN.md',OLD/'LOCK-DUAL.json',f,BASE_DIR/'probe.exe',A/'engine.rs',A/'seapunk/flow.csv'])
def evaluate():
    safe()
    h=read(DOC/'LOCK-RETURN.json')['hashes']
    assert h['combat-frontier-2b/mechanism/probe.exe']==digest(BASE_DIR/'probe.exe')
    invoke=types.FunctionType(trial.execute.__code__,dict(vars(trial),ready=safe,W=BASE_DIR))
    hp=validate()['hp']
    full=types.FunctionType(sea.fullhp.__code__,dict(vars(sea),Z=BASE_DIR,execute=invoke,hp=lambda:hp))
    prev={(int(x['a']),x['hp']):x for x in rows(A/'seapunk/flow.csv') if x['engine']=='duo2'and x['method']=='D21'}
    items=[]
    for a in CELLS:
        for k in (0,4,8):
            if now()>HAND:return
            cur=full(a,'probe',MODES,k)
            assert not any(float(x['tail'])for x in cur)
            for u in cur:
                if u['method']=='D21':
                    for key in ('J','states','segments','bid','turns','initial'):
                        assert u[key]==prev[a,u['hp']][key],(u,key)
            items.extend(cur)
    assert len(items)==len(CELLS)*12*9
    save(DOC/'RETURN-ROOT.csv',items)
    V=truth();cells=[]
    for a in CELLS:
        d={m:mean(float(t['J'])for t in items if t['method']==m and t['a']==a)-V[a]for m in MODES.split(',')}
        assert min(d.values())> -1.e-8
        D=d['D21'];fields=dict(draw=d['D20']-D,second=d['D10']-d['D20'],bag=d['D00']-d['D10'],convert=d['F00']-d['D00'],
             marginal=d['N00']-d['F00'],overbook=d['H00']-d['F00'],constant=d['C00']-D,second_first=d['D11']-D,
             draw_only=d['D10']-d['D11'],joint=d['D11']+d['D20']-d['D10']-D)
        assert abs(sum(fields[k]for k in ('draw','second','bag','convert','marginal'))-(d['N00']-D))<1.e-9
        cells.append(dict(a=a,side='R'if CELLS.index(a)%2==0 else 'P',**d,**fields))
    save(DOC/'RETURN-CELLS.csv',cells)
    result=[]
    for name in list(d)+list(fields):
        xs=sorted((u[name],u['a'])for u in cells)
        avg=lambda c:mean(u[name]for u in cells if u['side']==c)
        result.append(dict(test=name,all=mean(u[name]for u in cells),R=avg('R'),P=avg('P'),drop=mean(y for y,x in xs[:-1]),
            min=xs[0][0],best=xs[0][1],max=xs[-1][0],worst=xs[-1][1]))
    save(DOC/'RETURN-SUMMARY.csv',result)
    print({u['test']:round(u['all'],5)for u in result})
if __name__=='__main__':
    import inspect
    if 'build'in sys.argv:build()
    else:evaluate()
