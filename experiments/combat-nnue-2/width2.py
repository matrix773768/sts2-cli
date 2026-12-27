"""Cold instrumentation of the actual recursive menus. Do not use for timing."""
from stats2 import *
import build1 as b
from concurrent.futures import ThreadPoolExecutor
def make():
    src=(OUT/'r2/experiment.rs').read_text()
    src=b.replace(src,'fn inventory(p:',r'''
thread_local!{static OBS:std::cell::Cell<[usize;7]>=const{std::cell::Cell::new([0;7])};}
fn inventory(p:&mut Propose,s:State,width:usize,cap:usize)->Option<Vec<Front>>{
    let begin=p.w.trunc;
    let out=inner_inventory(p,s,width,cap);
    if width==2 {
        let mut q=OBS.get();
        let n=out.as_ref().map_or(0,Vec::len);
        q[n]+=1;
        q[4]+=usize::from(p.w.trunc!=begin);
        q[5]+=usize::from(forced_only(&s));
        q[6]+=n;
        OBS.set(q);
    }
    out
}
fn inner_inventory(p:''')
    src=b.replace(src,'println!("Z {}",at.elapsed().as_nanos());',r'''
        let a=OBS.replace([0;7]);
        println!("I {} {} {} {} {} {} {}",a[0],a[1],a[2],a[3],a[4],a[5],a[6]);
        println!("Z {}",at.elapsed().as_nanos());''')
    dest=OUT/'width'
    dest.mkdir()
    save(dest/'width.rs',src.encode())
    b.compile_one(dest,'measure',['--cfg','full','--extern','combat_math_engine=../reader/libcombat_math_engine.rlib','width.rs','-o','full.exe'])
def run():
    guard()
    make()
    plan=get('plan.json')
    rows=list(load_runs('screen'))
    def worker(j):
        out=[]
        with service('width',plan['L']['weights']['G']) as h:
            for r,v in rows[j::3]:
                for i,roll in enumerate(v):
                    for arm in ('E2','G4','T4','wide','T1'):
                        f=roll[arm]
                        rec=send(h,'battle',r,arm,12,24,f['salt'])
                        assert rec['B']==[[f['paid'],f['won'],f['last']]]
                        for x,y in zip(rec['D'],f['steps'],strict=True):
                            assert x[:17]==y[:17] and x[18:20]==y[18:20] and x[24:]==y[24:]
                        (fault,n1,n2,n3,cap,forced,size),=rec['I']
                        assert not fault and n2+n3==sum(z[25] for z in f['steps'])
                        out.append(dict(room=r['room'],rank=r['rank'],index=i,arm=arm,single=n1,two=n2,three=n3,
                           cap=cap,forced=forced,size=size,menus=n1+n2+n3))
        return out
    with ThreadPoolExecutor(3) as pool:
        v=sum(pool.map(worker,range(3)),[])
    table('RECURSION.csv',v)
    for arm in ('E2','G4','T4','wide','T1'):
        t=[z for z in v if z['room']=='Normal' and z['arm']==arm]
        n=sum(x['menus'] for x in t)
        print(arm,n,*[round(sum(x[k] for x in t)/n,6) for k in ('size','single','three','cap')])
if __name__=='__main__':run()
