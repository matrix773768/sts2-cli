"""Independent lower-only pass for high-width deterministic encounters.
Physical subsets and complete primitive actions as in reverse.rs. G, t and
the draw bag have a bijective representation in two u64 for a<=27.
"""
from make4 import *
from read4 import Reverse
from clock4 import *
def narrow(tag):
    q=source3('r'+tag[1:]);q=q.replace('unit.push(v[0].mul(H*4))','unit.push(v[0].mul(H))').replace('w*(4*H/list.0)','w*(H/list.0)')
    q=q.replace('cache:HashMap<(G,B,u8),U>', 'data:Vec<Vec<U>>,cache:HashMap<(u64,u64),u32>')
    q=q.replace('Self{a,nd,base','Self{data:Vec::new(),a,nd,base')
    q=q.replace('if let Some(&v)=self.cache.get(&(g,b,t)){self.hit+=1;return v}', '''assert!(matches!(g.i,7|19)&&self.a<=27);
    let l=u64::from_le_bytes([t,g.i,g.h[0],g.h[1],g.v[0],g.v[1],g.m,g.s]);
    let mut r=u32::from_le_bytes([g.w,g.q[0],g.q[1],g.f])as u64;
    for n in b{assert!(n<8);r=(r<<3)|n as u64}
    if let Some(&v)=self.cache.get(&(l,r)){self.hit+=1;return self.data[(v>>13)as usize][(v&8191)as usize]}''')
    q=q.replace('self.cache.insert((g,b,t),val);val','''let index=self.cache.len();assert!(index<16000000);
    if index&8191==0{self.data.push(Vec::with_capacity(8192))}
    self.data.last_mut().unwrap().push(val);
    assert!(self.cache.insert((l,r),index as u32).is_none());val''')
    q=q.replace('for _ in after..self.nd{q=q.mul(2520)}','''if after<self.nd{q=q.mul([1,2520,6350400,16003008000][self.nd-after])}''')
    return q
def ltag(a,t):
    return next('d'+str(n)for n in (8,11,14,17,20,23,24)if(360360*scale(a))**t*100000<2**(64*n))
def build_narrow(tag):
    f=K/f'build/{tag}.rs';put(f,narrow(tag).encode());compile_fast(tag,str(f.with_suffix('')))
def independent(i,a,y,trial=False):
    t=y['t'];tag=ltag(a,t)
    f=K/('low-test'if trial else 'review')/cell(i,a)/f'd{t:02}.json'
    if f.exists():return
    z=Reverse(tag);row=z.cell(a,roots(i),t);z.close()
    assert row['v']=={k:l for k,(l,u,m)in y['v'].items()}
    verified={k:[l]for k,l in row['v'].items()}
    if not trial:
        from verify4 import pathkey
        top=read(pathkey(i,a))
        assert top['source']==hashfile(proof(i,a))
        for k,(l,u,m)in y['v'].items():verified[k].append(read(proof(i,a))['roots'].get(k,'inf'))
        assert verified=={k:v[:2]for k,v in y['v'].items()}
    put(f,dict(engine=tag,stats=row.pop('counts'),method='lower-only+forced'if not trial else 'lower-only',parent=sha(raw(y)),v=verified,t=t,**{k:v for k,v in row.items()if k!='v'}))
    print(tag,i,a,t,round(row['wall']/1e9),round(row['peak']/1e6),now(),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='build':
        for tag in sys.argv[2:]:build_narrow(tag)
    elif sys.argv[1]=='test':
        for i,a,t in [(7,10,4),(7,19,3),(7,22,3),(19,22,3)]:independent(i,a,read(curve(i,a)/f'd{t:02}.json')if t!=4 else read(K/'pilot/7-10-4-1.json'),True)
    else:
        i,a=map(int,sys.argv[1:]);independent(i,a,composed(i,a)[-1])
