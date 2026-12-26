"""Can a certified prefix lower bound be *attained* within a larger horizon?
Outer recursion is Boolean OR / AND. Its numbers are not costs. Read every
accepted witness in a separate process with the original, unmodified solver."""
from forgeorder5 import *
import mathbuild,proof5
A=J/'attain'
def build(n,tag):
    def generate(w,modules):
        d=J/f'build/nxp{n}'
        assert hashfile(d/'math.rs')==read(d/'meta.json')['src']
        src=(d/'math.rs').read_text('utf8')
        core=src[src.index('            self.edges+=1;',src.index('    fn minimum(&mut self')):src.index('            if cost<best{best=cost}')]
        changes=[
        ('#[derive(Default)]\nstruct Game{','#[derive(Default,Clone)]\nstruct Game{'),
        ('struct Engine{','struct Engine{floor:FloorReader,gap:u8,'),
        ('    fn minimum(&mut self', '''    fn quote(&mut self,m:Move,t:u8,r:u8)->Result5<U>{
            let paid=self.scale[t as usize][r as usize].mul(m.cost as u64);
'''+core+'''            Ok(cost)
    }
    fn minimum(&mut self'''),
        ('    let mut engine=Engine{recent:', '''    assert_eq!(mode,0);
    let gap:u8=num(&mut x);assert!(gap<t);
    let floor=FloorReader{saves:HashMap::default(),game:game.clone(),turns:t,rolls,b:deal_unit,c:roll_unit,
        limit,cap,visited:0,edges:0,values:Slices::new(cap),distributions:HashMap::default(),scale:unit.clone()};
    let mut engine=Engine{floor,gap,recent:'''),
        ('                z.add(r,w as u128*(scale/d as u128));','''                if r.up==INF{z=UNPROVEN;break}
                z.add(r,w as u128*(scale/d as u128));'''),
        ('                    z.add(b,(r.3*phase_mass', '''                    if b.up==INF{z=UNPROVEN;break}
                    z.add(b,(r.3*phase_mass'''),
        ('        if m.cost>0{v.add(Bounds{lo:self.unit(t,r),up:self.unit(t,r)},m.cost as u128)}','        // Feasibility flag only. The original reader will price the witness.'),
        ('''        let mut best=Bounds{lo:INF,up:INF};let mut choice=0;
        for &act in &actions[..n]{
            let m=play(&self.game,s,act);
            if self.mode!=1&&m.cost>0&&self.unit(t,r).mul(m.cost as u64)>best.up{continue}''','''        let mut best=UNPROVEN;let mut choice=0;
        let h=t.saturating_sub(self.gap);
        let target=if h==0{ZERO}else{self.floor.minimum(s,h,r)?};
        for &act in &actions[..n]{
            let m=play(&self.game,s,act);
            if h==0{
                if m.cost!=0{continue}
            }else{
                if self.unit(h,r).mul(m.cost as u64)>target{continue}
                if self.floor.quote(m,h,r)?!=target{continue}
            }''')]
        for a,b in changes:
            assert src.count(a)==1,(a,src.count(a))
            src=src.replace(a,b)
        return src
    mathbuild.generate=generate
    mathbuild.build(tag,n)
def material(key):
    if key.startswith('19913-'):
        cfg=read(V/'plan.json')
        f=choose5.public(row('19913'),cfg['cards'][key[6:]])
        return f,0,'nxp', ['forgeafter']
    if key.startswith('11353-'):
        import completepair5 as cp
        cp.setup2()
        return w.context(*key.split('-')[1:]),0,'cp',['completepairs','relief']
    raise ValueError(key)
def trial(key,h,t,limit=50000000,cap=1800000):
    f,op,ver,dirs=material(key)
    g=Game(f);s=g.init
    lower=[]
    for tag in dirs:
        p=J/f'reach/{tag}/{key}/{h:02}/result.json'
        if not p.exists():continue
        v=evidence5.norm(p)
        assert v['root']==sha(raw(f))
        if v['lo']:lower.append(v)
    assert lower and len({v['lo']for v in lower})==1
    v=lower[0]
    d=A/key/f'{h}-{t}'
    width=width5(g,t,0)
    if not width:return
    w1=max(16,width)
    if (d/'summary.json').exists():return read(d/'summary.json')
    d.mkdir(parents=True,exist_ok=True)
    while ram()[1]<8000000000 and left()>3900:time.sleep(10)
    if left()<=3900:return
    m=Machine('att'+str(w1),d)
    call=m.call
    m.call=lambda *args:call(*args,t-h)
    a=stamp(m)
    try:q=m.solve(g,s,t,0,limit,cap,0,'choice.txt');b=stamp(m)
    finally:m.close()
    r=dict(root=sha(raw(f)),key=key,op=op,h=h,t=t,lo=v['lo'],lower=v['source'],at=now(),cpu=b[1]-a[1],wall=b[0]-a[0],
           peak=b[2],boolean=q,build=m.meta['src'],ver=ver+str(w1),limit=limit,cap=cap)
    if q.get('up')=='0':
        m=Machine(r['ver'],d)
        try:z=proof5.audit(m,g,s,t,0,1900000,'choice.txt')
        finally:m.close()
        assert z['value']==v['lo'] and q['proof']==z['states']
        r.update(exact=z,policy=hashfile(d/'choice.txt'))
    print(key,h,t,v['lo'],q.get('stop','ok'),'exact'in r,q.get('nodes'),q.get('proof'),round(r['wall']/1e9,3),now(),flush=True)
    store(d/'summary.json',r)
    return r
def pilot():
    for name in ['RageCard','EvilEye','Havoc','BurningPact']:
        key='19913-'+name
        r=trial(key,2,3)
        if name!='BurningPact':
            q=read(J/f'reach/forgeafter/{key}/03/result.json')['solve']
            assert ('exact'in r)==(q['up']==q['lo']==r['lo'])
def show():
    out=[]
    for p in sorted(A.glob('*/*/summary.json')):
        x=read(p);z=x['boolean']
        if x.get('exact'):
            assert hashfile(p.parent/'choice.txt')==x['policy']
            assert x['exact']['value']==x['lo']==read(J/x['lower'])['low']['value']
        out.append(dict(key=x['key'],depth=x['h'],horizon=x['t'],lower=x['lo'],reached=int('exact'in x),stop=z.get('stop','done'),
            wall=x['wall']/1e6,cpu=x['cpu']/1e6,peak=x['peak'],outer_nodes=z.get('nodes',''),witness=z.get('proof',''),
            witness_src=p.relative_to(J).as_posix(),source=x['lower']))
    sheet('ATTAIN',out)
if __name__=='__main__':
    if sys.argv[1]=='build':build(int(sys.argv[2]),'att'+sys.argv[2])
    if sys.argv[1]=='pilot':pilot()
    if sys.argv[1]=='test':trial(sys.argv[2],*map(int,sys.argv[3:]))
    if sys.argv[1]=='report':show()
