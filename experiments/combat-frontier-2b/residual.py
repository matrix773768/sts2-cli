"""Turn the conditional centering idea into an independent public policy."""
from centre import *
from bench import trial,types
import sea
Z=W/'residual'
PILOT='D21,Z_0_3_15_3,V_2_2_10_3,V_4_3_15_3,V_8_4_25_3,H_0_3_15_3,R_4_3_15_3'
def text():
    s=source()
    for x,y in [
        ('    calls:u64,quotes:u64,','''    calls:u64,quotes:u64,more:More,swings:Map<Fight,f64>,
    revised:Map<Hand,Choice>,sites:usize,paths:usize,changed:usize,moves:u64,'''),
        ('        let tag=name.as_bytes();assert!(tag.len()', '''        let flag=settings(name);
        let tag=b"D21";assert!(tag.len()'''),
        ('let mut act=PairActor{arm:name.into(),','let mut act=PairActor{arm:name.into(),more:flag,'),
        ('let choice=actor.pick(s);','let choice=actor.online(s);'),
        ('let act=actor.pick(s);','let act=actor.online(s);'),
        ('let b=a.pick(s);','let b=a.online(s);'),
        ('    let rest=wave.values()', '''    println!("COUNTS,{},{},{},{},{},{}",actor.arm,hp[0],hp[1],actor.sites,actor.changed,actor.paths);
    let rest=wave.values()'''),
        ('        "ask"=>{','''        "test"=>{
            let mut c=PairActor::new(i,a,end,"D21");
            for line in io::stdin().lock().lines(){
                let t=line.unwrap();
                let mut row=t.split_whitespace();
                let seed:u64=row.next().unwrap().parse().unwrap();
                let s=pair_state(&row.by_ref().take(30).map(|x|x.parse().unwrap()).collect::<Vec<u8>>());
                for item in row{
                    let (word,q)=item.split_once(':').unwrap();
                    let mut k=opening(s,word.parse().unwrap());
                    k.quote=q.parse().unwrap();
                    for l in 0..66{print!("{:.12} ",c.route(s,k,seed+4*l,b'V'))}
                }
                println!();io::stdout().flush().unwrap()
            }
        },
        "ask"=>{''')]:
        s=once(s,x,y)
    raw=(X/'pipeline.rs').read_text('utf8')
    return s+'\n'+raw[raw.index('fn opening('):raw.index('impl Continuation')]+'\n'+(X/'residual.rs').read_text('utf8')
def prepare():
    safe()
    Z.mkdir(exist_ok=True);src=Z/'policy.rs'
    raw=text()
    if not src.exists():src.write_bytes(raw.encode())
    assert src.read_bytes()==raw.encode()
    env=dict(vars(instrument),ready=safe,W=A,Z=Z)
    exec(once(inspect.getsource(instrument.build),'exe=W/','exe=Z/'),env)
    if not (Z/'online.exe').exists():env['build']('online',src)
def invoke():
    return types.FunctionType(trial.execute.__code__,dict(vars(trial),ready=safe,W=Z))
def proof(a,n):
    u=load_q(a)
    x=locations(a,'D21')
    assert digest(x)==read(x.with_suffix('.ok'))['sha']
    y=np.load(x,mmap_mode='r')
    subset=set(np.linspace(0,len(u)-1,n,dtype=int))
    states,idx=cases(a)
    hi=0;dev=0;count=0;lo=0
    with subprocess.Popen([Z/'online.exe','test','8',str(a),'1.1','0','13','0','D21'],stdin=-1,stdout=-1)as p:
        try:
            for at,(j,seed,z)in enumerate(u):
                menu=z[2];begin=lo;lo+=len(menu)
                if at not in subset:continue
                turn,s=states[j][:2]
                req=(seed,*vector(turn,s),*[f'{v[0]}:{v[2]}' for v in menu])
                p.stdin.write((' '.join(map(str,req))+'\n').encode());p.stdin.flush()
                v=np.fromstring(p.stdout.readline().decode(),sep=' ').reshape(len(menu),66)
                d=np.array([r[4]for r in menu])-y[begin:lo,:,2]
                hi=max(hi,peak(p));assert hi<5.5e9
                dev=max(dev,float(abs(v-d).max()))
                count+=v.size
                assert dev<1.e-8,(a,j,dev)
        finally:p.stdin.close()
        assert p.wait()==0
    print('agree',a,n,dev,hi,count,flush=True)
    return dict(a=a,n=n,diff=dev,peak=hi,checked=count)
def pilot(a):
    hp=validate()['hp'][0]
    exe=invoke()
    d=Z/'pilot';d.mkdir(exist_ok=True)
    for m in PILOT.split(','):
        out=d/f'{a}-{m}.csv'
        ms=exe('online','flow',8,a,24,13,0,m,out,hp).splitlines()
        print(ms[0],ms[1][:78],round(read(out.with_suffix('.run'))['elapsed'],3),flush=True)
    base=[rows0 for rows0 in rows(A/'seapunk/flow.csv')if rows0['engine']=='duo2'and rows0['method']=='D21'and rows0['hp']==hp and int(rows0['a'])==a][0]
    vals=[next(csv.reader((d/f'{a}-{m}.csv').read_text().splitlines()[1:]))for m in PILOT.split(',')[:2]]
    assert vals[0][2:16]==vals[1][2:16]and base['J']==vals[0][4]
    order=','.join(u for u in PILOT.split(',')if not u.startswith('Z'))
    data=exe('online','bench',8,a,24,13,4,order,d/f'{a}-time.csv',hp)
    t=collections.defaultdict(list)
    for r in csv.reader(data.splitlines()):t[r[1]].append(int(r[7])/1e6)
    print({k:round(mean(v),2)for k,v in t.items()},flush=True)
if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='proof':save(DOC/'IDENTITY.csv',[proof(a,35)for a in [15,20,19,24]])
    elif sys.argv[1]=='check':proof(15,6)
    else:pilot(int(sys.argv[1]))
