"""Additional timing controls. Generate in a new directory. Do not modify the scored version."""
from pair_report import *
from instrument import build
choices='K21,L21,S21,I21,J21,D21'
def make():
    lock=read(D/'LOCK-DUAL.json')
    def src(k):
        p=E/(k+'.rs')
        assert digest(p)==lock['sha256'][p.relative_to(R.parent).as_posix()]
        return p.read_text('utf8')
    main=src('duo')
    value=src('surface')
    act=src('pair_act')
    def flip(s,*pairs):
        for a,b in pairs:
            assert s.count(a)==1,a
            s=s.replace(a,b)
        return s
    value=flip(value,('u8,[u8;2],u8)','u8,[u8;2],u8,u8)'),
        ('due:[u8;2],flat:bool','due:[f64;2]'),('fn far(&mut self,z:u8,v:[u8;2],f:u8)','fn far(&mut self,z:u8,v:[u8;2],f:u8,base:u8)'),
        ('let key=(z,v,f);','''let base=if matches!(self.tag,b'L'|b'S'){base}else{z};
        let due0=self.forecast(z,base,(base+3).min(self.end),true);
        let key=(z,v,f,base);'''),
        ('self.far(z+1,v,opt.f)','self.far(z+1,v,opt.f,if z+1>=base+3{z+1}else{base})'),
        ('opt,prices,due.hit,self.flat','opt,prices,due0'))
    assert value.count('pays(')==3
    value=value.replace('pays(','disburse(').replace('y.guard,flat','y.guard')
    act=flip(act,('arm:String,flat:bool,','arm:String,flat:bool,tag:u8,single:Option<Box<PairActor>>,'),
        ("b'D'|b'M'","b'D'|b'M'|b'I'|b'J'|b'K'|b'L'|b'S'"),
        ("flat:tag[0]==b'M',","tag:tag[0],flat:matches!(tag[0],b'M'|b'I'),"),
        ('        act\n','''        if matches!(tag[0],b'I'|b'K'|b'L'|b'S'|b'J'){
            act.single=Some(Box::new(Self::new(i,a,end,if tag[0]==b'J'{"M21"}else{"D21"})));
            act.verify_clock()
        }
        act
'''),('self.far(g.z,g.v,g.f)','self.far(g.z,g.v,g.f,g.z)'),
        ('let due=enemy(self.i,s.g.z).hit;','''let z=s.g.z;
        let due=if live{enemy(self.i,z).hit.map(|u|u as f64)}else{
            let lo=z+depth-self.detail;
            self.forecast(z,lo,lo+self.detail,false)
        };'''),
        ('let flat=self.flat && !live;\n                let now=pays(hp,due,s.d+y.guard,flat);','let now=disburse(hp,due,s.d+y.guard);'),
        ('fn pick(&mut self,s:Hand)->Choice{','''fn pick(&mut self,s:Hand)->Choice{
        if s.g.hp.contains(&0){
            if let Some(one)=&mut self.single{return one.pick(s)}
        }'''))
    for k,x in zip(['plan','fast','surface','pair_act','pair_score'],[src('plan'),src('fast'),value,act,src('pair_score')]):
        main=flip(main,(f'include!("{k}.rs");',x))
    main+='\n'+(E/'clock2.rs').read_text('utf8')
    p=W/'temporal.rs'
    if p.exists():assert p.read_text('utf8')==main
    else:p.write_text(main,'utf8')
    if not (W/'temporal.exe').exists():build('temporal',p)
def one(i,a,k):
    hp=','.join(slices(i,a)[k])
    path=namepath(f'temporal-{k}','flow',i,a)
    data=readscore(execute('temporal','flow',i,a,24,13,0,choices,path,hp),i,a,13)
    assert len(data)==len(hp.split(','))*6 and not any(float(x['tail'])for x in data)
    base=readscore(namepath(f'dual-{k}-24','flow',i,a).read_text('utf8'),i,a,13)
    for r,b in zip([x for x in data if x['arm']=='D21'],[x for x in base if x['arm']=='D21'],strict=True):
        for v in ('J','x','y','count','initial','bid','turns'):assert r[v]==b[v],(r,b)
    print(i,a,k,round(read(path.with_suffix('.run'))['elapsed'],2),flush=True)
    return data
def go(n):
    make()
    if not (D/'LOCK-CLOCK2.json').exists():
        for i,a in ((7,0),(8,4)):one(i,a,0)
        lock('LOCK-CLOCK2',dict(methods=choices,clock='CLOCK2.md',on='same 29 transfer cells and 6 developer cells. Explanation only. Compare D21 against K21 and break down L21/S21 and I21/J21. Same HP weights, scoring, public menus and tails.',budget='5 roots per batch, score 24, no unpriced credit'),[W/'temporal.exe',W/'temporal.rs',D/'CLOCK2.md',W/'dual-roots.csv'])
    assert digest(W/'temporal.exe')==read(D/'LOCK-CLOCK2.json')['sha256']['combat-frontier-2/temporal.exe']
    todo=[(i,a,k)for k in range(4)for i,a in allpairs if k<len(slices(i,a))]
    with ThreadPoolExecutor(n)as pool:main=list(pool.map(lambda t:one(*t),todo))
    data=list(itertools.chain.from_iterable(main))
    save(W/'temporal-roots.csv',data)
    combine(data,'CLOCK2',choices.split(','))
if __name__=='__main__':go(int(sys.argv[1]))
