"""Diagnostics only. The joint coordinates in the FIRST hand use the sealed Rust menu.
Ignore optional benefit from newly drawn cards. A pending return blocks the suffix."""
from lab8 import *
from public8 import wire
from lock8 import f4
def compile_diagnostic():
    verify('M_LOCK')
    aux="""
        "capacity"=>{
            let mut stats=[0f64;5];
            for &(cards,rest,prob)in engine.deal(stock,5,engine.samples).iter(){
                let s=engine.open(body,cards,rest);
                let threat=engine.schedule[0].0.iter().sum::<u16>();
                let mut flags=[false;5];
                let mut best=[0;5];
                for m in engine.menu(s,false,false).iter(){
                    if !m.legal(body.hp){continue}
                    let hit=m.left(body.hp)==[0,0];
                    let safe=m.block>=threat;
                    let tests=[hit,safe,hit&&safe,hit||safe,m.damage.iter().sum::<u16>()>=6&&safe];
                    for i in 0..5{if tests[i]&&!flags[i]{flags[i]=true;best[i]=m.word}}
                }
                for i in 0..5{if flags[i]{stats[i]+=prob}}
                println!("X {cards} {} {prob:.16} {} {} {} {} {}",rest.b,best[0],best[1],best[2],best[3],best[4]);
            }
            println!("B {} {} {} {} {}",stats[0],stats[1],stats[2],stats[3],stats[4])
        },
"""
    p=(E/'feed.rs').read_text()
    v=(E/'core.rs').read_text().replace('include!("feed.rs");',p.replace('    match mode{','    match mode{'+aux))
    for k in ['stock','joint','allocation']:v=v.replace('include!("'+k+'.rs");',(E/(k+'.rs')).read_text())
    f=W/'src/capacity.rs';put(f,v.encode())
    flags=get(W/'bin/proto.json')['flags']
    out=W/'bin/capacity.exe';assert not out.exists()
    subprocess.run(flags[:-3]+[str(f),'-o',str(out)],check=True,env=dict(os.environ,PATH=str(BIN)+os.pathsep+os.environ['PATH']))
    log(W/'bin/capacity.json',dict(src=digest(f),exe=digest(out)))
def read():
    tick('capacity',True);verify('RANK')
    queries=[];names=[]
    for r in rows(D.parent/'combat-frontier-7/HAND.csv'):
        for top in (1,0):
            queries.append(f4(r,top,mode='capacity'));names.append(('window',r['j'],top))
    from public8 import Outside
    for m in get(W/'nominations.json'):
        o=m['o'];n=o['n']
        q=get(W/'measure/Plan'/(o['id']+'.gz'))['capture'][str(o['step'])][0]
        for i,u in enumerate(q):
            if u['hp']is not None:continue
            try:raw,loss=wire(u['bound'],mode='capacity',samples=16)
            except Outside:continue
            names.append(('native',n,i));queries.append(raw)
    out=[];exe=W/'bin/capacity.exe';assert digest(exe)==get(W/'bin/capacity.json')['exe']
    raw=subprocess.check_output([exe],input=''.join(queries).encode())
    put(W/'conditions.gz',gzip.compress(raw,mtime=0))
    for (kind,n,i),group in zip(names,raw.split(b'.\n')[:-1],strict=True):
        *lines,stat=group.splitlines()
        assert abs(sum(float(x.split()[3])for x in lines)-1)<1e-9
        k,h,j,e,q=map(float,stat.split()[1:])
        # On some hands two separate plans can kill or defend, but no single
        # feasible plan can do both. Inclusion-exclusion measures the former.
        overlap=h+k-e
        assert -1e-9<=j<=overlap+1e-9 and overlap<=min(k,h)+1e-9 and e<=1+1e-9
        out.append(dict(kind=kind,n=n,i=i,kill=k,hold=h,both=j,either=e,attack6hold=q,
             separately=overlap,conflict=overlap-j,overstatement=min(h,k)-j))
    table('CAPACITY',out)
    for kind in ('window','native'):
        z=[r for r in out if r['kind']==kind]
        print(kind,len(z),sum(t['overstatement']>1e-9 for t in z),max(z,key=lambda t:t['overstatement']))
if __name__=='__main__':compile_diagnostic()if sys.argv[1]=='build'else read()
