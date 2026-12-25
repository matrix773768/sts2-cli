"""Second chance replacement after a resident-state stop. No bound lossy merge."""
from binary4 import *
from slab4 import final
def clocked(tag):
    q=writer(tag)
    q=q.replace('struct Solver{','struct Solver{clock:usize,meta:Vec<(G,B,bool)>,')
    q=q.replace('Self{a,out:', 'Self{a,clock:0,meta:Vec::new(),out:')
    q=q.replace('let slot=&mut self.slabs', 'self.meta[p as usize].2=true;let slot=&mut self.slabs')
    j=q.index('if let Some(p)=idx{',q.index('z.add(y,2*'))
    k=q.index('fn menu(',j)
    q=q[:j]+'''if let Some(&p)=self.pre.get(&(g,b)){
            self.slabs[(p>>13)as usize][(p&8191)as usize]=(t,z)
        }else{
            let mut p=self.pre.len();
            const LIM:usize=3900000;
            if p<LIM{
                if (p&8191)==0{self.slabs.push(Vec::with_capacity(8192))}
                self.slabs.last_mut().unwrap().push((t,z));self.meta.push((g,b,false));
            }else{
                loop{
                    p=self.clock;self.clock=(p+1)%LIM;
                    let (gg,bb,hit)=self.meta[p];
                    if hit{self.meta[p].2=false;continue}
                    assert_eq!(self.pre.remove(&(gg,bb)),Some(p as u32));
                    self.meta[p]=(g,b,false);self.slabs[p>>13][p&8191]=(t,z);break
                }
            }
            assert!(self.pre.insert((g,b),p as u32).is_none())
        }
        z
    }
    '''+q[k:]
    return q
def build_clock(tag):
    f=K/f'build/{tag}.rs';put(f,clocked(tag).encode());compile_fast(tag,str(f.with_suffix('')))
def retry(i,a):
    old=loadpath(i,a)[-1];v=curve(i,a,'retry')
    assert (curve(i,a)/'stop.json').exists() and gap(old)
    cfg=None;last=None;rule='depth'
    for t in range(old['t'],33,2):
        if not cap(a,t):rule='width';break
        f=v/f'd{t:02}.json'
        if f.exists():y=read(f)
        else:
            tag='l'+ctag(a,t)[1:]
            reset=int(tag!=cfg)
            if reset:
                if cfg:z.close()
                while avail()<5e9:time.sleep(15)
                cfg=tag;z=DP(tag)
            y=layer(z,i,a,t,reset)
            if t==old['t']:assert old['v']==y['v']
            put(f,dict(y,i=i,a=a,at=now(),engine=tag,reset=reset))
        print(i,a,t,float(gap(y)),y['stats'][9],round(y['wall']/1e9),round(y['peak']/1e6),now(),flush=True)
        if not gap(y):rule='equal';break
        if y['peak']>6.5e9 or last and y['wall']>12*last['wall']:rule='cost';break
        last=y
    if cfg:z.close()
    put(v/'stop.json',dict(t=y['t'],at=now(),reason=rule))
def composed(i,a):
    p=loadpath(i,a);r=loadpath(i,a,'retry')
    if r:
        assert p[-1]['v']==r[0]['v']and p[-1]['t']==r[0]['t']
    return p+r
def extend(i,a,low=False):
    if not(curve(i,a,'retry')/'stop.json').exists():retry(i,a)
    y=composed(i,a)[-1]
    if gap(y):return
    if not proof(i,a).exists():
        while avail()<5.4e9:time.sleep(12)
        path=K/f'policy/{cell(i,a)}-{time.time_ns()}.bin';guard(6e9)
        tag=y['engine'];z=Writer(tag,path);lab=Lab();t=y['t']
        result=layer(z,i,a,t)
        assert y['v']==result['v']
        st=tick(z.p)
        for g in roots(i):total=z.emit(a,t,g,deck(a))
        cost=elapsed(st,z.p)
        if a in g2 and not records(i,a).exists():put(records(i,a),labels(i,a,t,z,lab))
        z.close()
        values={k:v[1]for k,v in y['v'].items()}
        r=validate(path,i,a,t,values,lab);lab.close()
        put(proof(i,a),dict(i=i,a=a,t=t,roots=values,parent=sha(raw(y)),regenerated=result,engine=tag,deals=total-r['count'],cost=cost,**r))
        print('proof',i,a,total,now(),flush=True)
    if low:
        from auxiliary4 import independent_ends
        while avail()<3e9:time.sleep(12)
        independent_ends(i,a)
    else:
        while avail()<4.8e9:time.sleep(12)
        final(i,a,y)
if __name__=='__main__':
    if sys.argv[1]=='build':
        for tag in sys.argv[2:]:build_clock(tag)
    elif sys.argv[1]=='follow':
        a=int(sys.argv[2])
        while not(curve(7,a)/'stop.json').exists():time.sleep(20)
        if gap(loadpath(7,a)[-1]):extend(7,a,True)
    else:extend(*map(int,sys.argv[1:]))
