"""Post-lock mechanism study. Never change b, the roster, stage limits or its timings."""
from verify6 import *
from compile6 import compile5,once
MORE=['E-B','E-P','E-C','J51-P','J173-P']
def build():
    z=lock();guard()
    d=OUT/'build/c';d.mkdir(parents=True)
    b=OUT/'build/b';assert digest(b/'serve.rs')==z['engine']['source']
    for n in ['definitions5.rs','facts5.rs','online5.rs']:save(d/n,(b/n).read_bytes())
    src=(b/'serve.rs').read_text('utf8')
    src=once(src,'pub fn mass(game:&Game,m:Move,limit:usize)->Option<(u64,Mass)> {','''pub fn mass(game:&Game,m:Move,limit:usize)->Option<(u64,Mass)> {
    measure_mass6(game,m,limit,&mut 0)
}
fn measure_mass6(game:&Game,m:Move,limit:usize,bill:&mut u64)->Option<(u64,Mass)> {''')
    src=once(src,'    (v.len()<=limit).then_some((d,v))','''    if v.len()>limit{*bill+=v.len()as u64;return None}
    Some((d,v))''')
    src=once(src,'    pub memo:Table, pub root:Node, pub m:Meter, pub cap:u64, pub atoms:usize','''    pub memo:Table, pub root:Node, pub m:Meter, pub cap:u64, pub atoms:usize,
    pub discarded:u64, pub blocked:u64,''')
    src=once(src,'Self{memo:Table::default(),root:(s,a,t),m:Meter::default(),cap,atoms}',
        'Self{memo:Table::default(),root:(s,a,t),m:Meter::default(),cap,atoms,discarded:0,blocked:0}')
    src=once(src,'            else if let Some((d,l))=mass(g,m,self.atoms){','''            // Stop constructing new stochastic laws once refused rows alone exceed the allowance.
            // A refusal keeps the payment, zero extra lower and infinite extra upper.
            else if self.discarded>=2*self.cap && (m.draw!=0||m.state.x[FORK]!=0) {
                self.blocked+=1; self.m.omit+=1
            }
            else if let Some((d,l))=measure_mass6(g,m,self.atoms,&mut self.discarded){''')
    src=once(src,'            work=dp.m.nodes;self.spent+=work;', '''            work=dp.m.nodes;self.spent+=work;
            println!("W6 {step} {} {} {}",dp.discarded,dp.blocked,lim.cap);''')
    save(d/'serve.rs',src.encode())
    cmd=compile5(d,'compile',['--cfg','full','--extern','combat_math_engine='+str(LIB),'serve.rs','-o','serve.exe'])
    meta=dict(cmd=cmd,sha=digest(d/'serve.exe'),lib=digest(LIB),parent=digest(b/'serve.rs'),source=digest(d/'serve.rs'),
        patch=digest(HOME/'meter6.py'),plan=MORE,kind='post-lock development only: cap wasted continuation support, re-run all E and both strict students')
    print('meter',save(d/'meta.json',meta))
def live():
    z=lock();rows=get('pool.gz');workers=z['workers']
    m=get('build/c/meta.json');assert m['patch']==digest(HOME/'meter6.py')and m['plan']==MORE
    at=elapsed()
    def part(i):
        with serve('c')as p:
            game(p,group('pilot')[6],0,config('B'))
            for pos in range(i,512,workers):
                f=f'extra/{pos}.gz'
                if (OUT/f).exists():continue
                a,b,k,w,e=z['grid'][pos];r=rows[a]
                games={n:execute(p,r,k,n)for n in rotate(MORE,pos)}
                save(f,dict(pos=pos,key=k,games=games))
                if not pos%96:print(pos,elapsed()-at)
    with ThreadPoolExecutor(workers)as pool:list(pool.map(part,range(workers)))
def redo():
    z=lock();rows=get('pool.gz');out=[];diff=[];watchdog=Counter()
    with old.serve('v35p')as tr:
        for pos in range(512):
            u=get(f'extra/{pos}.gz');b=get(f'math/{pos}.gz');r=rows[pos//4]
            assert u['key']==b['key']==z['grid'][pos][2]and u['pos']==pos and set(u['games'])==set(MORE)
            for name,g in u['games'].items():
                y=b['games'][name]
                ss=prior.replay(tr,r,u['key'],g)
                assert all(code(s)==x[14]for s,x in zip(ss,g['T'],strict=True))
                assert old.check(g);watchdog['replayed']+=1
                js=g.get('J',[]);met=g.get('W6',[])
                assert len(js)==len(met)
                for j,w in zip(js,met,strict=True):
                    assert j[0]==w[0] and (not w[2]or w[1]>=w[3]*2)
                    watchdog['tripped']+=bool(w[2])
                changed=flat(g)!=flat(y)
                if name.endswith('-P'):prefix(b['games'][name.split('-')[0]+'-B'],g)
                else:assert not changed
                if changed or prior.control(y)!=prior.control(g):diff.append([pos,name])
                for j in js:
                    if j[4]==1:
                        assert j[:30]in [x[:30]for x in y['J']if x[4]==1]
                        watchdog['reproduced']+=1
                out.append(dict(index=pos,arm=name,paid=g['B'][0][0],ms=g['wall']/1e6,old_ms=y['wall']/1e6,cpu=g['cpu']/1e6,
                   discarded=sum(w[1]for w in met),prevented=sum(w[2]for w in met),swapped=int(changed),proof=int(prior.control(g)!=None)))
    hist=[]
    for a in MORE:
        vs=[r for r in out if r['arm']==a]
        hist.append(dict(arm=a,n=len(vs),paid=mean(t['paid']for t in vs),proofs=sum(t['proof']for t in vs),swapped=sum(t['swapped']for t in vs),
            guards=sum(t['prevented']>0 for t in vs),discarded=sum(t['discarded']for t in vs),prevented=sum(t['prevented']for t in vs),
            mean=mean(t['ms']for t in vs),cpu=mean(t['cpu']for t in vs),old=mean(t['old_ms']for t in vs),
            p95=sorted(t['ms']for t in vs)[486],maximum=max(t['ms']for t in vs),ink=mean(t['ms']for t in vs if 476<=t['index']<480)))
    table('METER.csv',hist)
    print(watchdog,diff,len(out))
    save('checks/extra.gz',dict(rows=out,counts=watchdog,differences=diff))
if __name__=='__main__':
    for a in sys.argv[1:]:globals()[a]()
