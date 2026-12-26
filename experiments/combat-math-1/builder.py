"""Two monomorphizations of the same Rust primitives. No old generate / card / advance in compact."""
from ctx import *
import mathbuild,compile5
def splice(s,left,right,new):
    i=s.index(left);j=s.index(right,i+len(left))
    return s[:i]+new+'\n'+s[j:]
def one(s,left,right):
    assert s.count(left)==1,left
    return s.replace(left,right)
def src(f):return (HERE/f).read_text('utf8')
def compact(mode):
    if mode=='exact':
        q=(FOUR/'kernel.rs').read_text('utf8').replace('const N:usize=8;', 'const N:usize=16;')
        q=one(q,'struct Solver{','struct Solver{program:Program,')
        q=one(q,'Self{a,pre:', 'Self{a,program:Program::lower(deck(a)),pre:')
    else:
        q=compile5.source5()
        assert sha(q.encode())==read(J/'build/v02/meta.json')['src']
        q=one(q,'struct Search{','struct Search{program:Program,')
        q=one(q,'z=Search{a:x[1]', 'z=Search{program:Program::lower(deck(x[1])),a:x[1]')
        if mode=='audit':
            q=q[:q.index('fn main(){')]+src('audit.rs')
    q=splice(q,'fn advance(', 'fn cost(',src('common.rs')+src('compact.rs'))
    q=one(q,'generate(a,g,e,d,0,0,Z,&mut r);','self.program.emit(g,e,d,0,Z,&mut r);')
    q=one(q,'if (0..10).any(|k|o.need[k]>h[k])','if !fits(h,o.need)')
    assert 'generate('not in q
    return q
def wide(mode):
    q=mathbuild.generate(32)
    assert sha(q.encode())==read(J/'build/m40b/meta.json')['src']
    q=splice(q,'        0=>[(0,0),(8+k,1)', '        18=>[(0,0)',
        '        0|4|7|19=>enemy_hit(i,m as u8,k,j),')
    q=splice(q,'        0=>{y[PH]=1+(m%3);','        18=>if m==0', '''        0|4|7|19=>{
            let (p,k,q,intents)=cycle(g.enemy,m,y[BOOST],[y[0],y[1]],g.enemy==4&&y[GATE]!=0);
            y[PH]=p;y[BOOST]=k;y[SHIELD..SHIELD+2].copy_from_slice(&q);
            if g.enemy==4&&m==2{y[PV]=3;y[GATE]=1}
            out.intents=intents
        },''')
    q=one(q,'    take(&mut z.h,k);\n    if cheap','''    let op=effect(id,c.up,price(c,s,k),c.hit,c.block,s.x[loc(VUL,j)]>0);
    take(&mut z.h,k);
    if cheap''')
    q=one(q,'z.x[E]-=price(c,s,k)','z.x[E]-=op.fee')
    q=one(q,'else if c.block>0{c.block+', 'else if op.guard>0{op.guard+')
    q=one(q,'else{c.hit})as u16+s.x[STR]', 'else{op.base})as u16+s.x[STR]')
    q=one(q,'else if id==FIGHT||id==12||(id==11&&s.x[loc(VUL,j)]>0){2}else{1}', 'else if id==FIGHT{2}else{op.hits}')
    q=one(q,'(raw as u32*mul as u32*vul as u32/200).min(255)as u8','strike_points(raw,mul as u32,vul==3)')
    q=one(q,'match id{2=>2+c.up,23=>1,24=>1+c.up,29=>s.x[loc(VUL,target)],_=>0}', 'if id==29{s.x[loc(VUL,target)]}else{op.vulnerable}')
    q=one(q,'6=>o.draw=1+c.up,\n        7=>o.draw=1,','6|7=>o.draw=op.draw,')
    q=one(q,'let mut paid=n.saturating_sub(self.x[loc(SHIELD,j)]);','let (paid,shield)=absorb(255,self.x[loc(SHIELD,j)],n);let mut paid=255-paid;')
    q=one(q,'self.x[loc(SHIELD,j)]=self.x[loc(SHIELD,j)].saturating_sub(n);','self.x[loc(SHIELD,j)]=shield;')
    q=one(q,'\n    if z.x[CHOICE]==0{fan(z)}','''
    // Unique Sown Bash, no repeat or auto-play modifiers in this contract.
    if id==2 && s.x[159]!=0 {z.x[E]+=s.x[159];z.x[159]=0}
    if z.x[CHOICE]==0{fan(z)}''')
    if mode=='wideGrant':
        from grantbuild5 import PATCHES
        for old,new in PATCHES:q=one(q,old,new)
    if mode=='wide8':q=one(q,'const N:usize=32;','const N:usize=8;')
    if mode=='wideStat':
        q=one(q,'    table:HashMap<(State,u8,u8,u8,u8,usize,bool),Bounds>', '    distinct:HashMap<Key,bool>,shuffles:u64,\n    table:HashMap<(State,u8,u8,u8,u8,usize,bool),Bounds>')
        q=one(q,'table:HashMap::default(),bags:', 'distinct:HashMap::default(),shuffles:0,table:HashMap::default(),bags:')
        q=one(q,'        self.nodes+=1;', '        self.distinct.insert((s,t,r),true);self.nodes+=1;')
        q=one(q,'        let key=(s,n,t,credit,m.intents,m.after,m.turn);','''        if s.x[FORK]==0&&size(s.b)<n&&s.r!=0{self.shuffles+=1}
        let key=(s,n,t,credit,m.intents,m.after,m.turn);''')
        q=one(q,'engine.witness.len(),solved,engine.nodes,','engine.distinct.len(),solved,engine.shuffles,')
    return src('common.rs')+q
def compile1(tag,mode):
    safe1()
    dest=M/'build'/tag;dest.mkdir(parents=True,exist_ok=False)
    text=wide(mode) if mode.startswith('wide')else compact(mode)
    path=dest/'code.rs';put1(path,text.encode())
    meta=read(J/'build/v02/meta.json');args=meta['args'][:-3]
    if mode=='scalar':args+=['--cfg','scalar']
    if mode=='audit':args+=['--cfg','meter']
    exe=dest/('math.exe'if mode.startswith('wide')else 'roll.exe')
    args+=[str(path),'-o',str(exe)]
    t=time.monotonic()
    with (dest/'log.txt').open('xb')as f:
        r=subprocess.run(args,cwd=dest,env=dict(os.environ,PATH=str(Path(args[0]).parent)+os.pathsep+os.environ['PATH']),stdout=f,stderr=subprocess.STDOUT)
    if r.returncode:
        print((dest/'log.txt').read_text('utf8',errors='replace')[:1800]);r.check_returncode()
    h=hashfile(exe)
    put1(dest/'meta.json',dict(binary=h,src=hashfile(path),mode=mode,args=args,seconds=time.monotonic()-t,at=now(),
         state_bytes=160,limbs=8 if mode=='wide8' else 32 if mode.startswith('wide')else 16,wide=True,source=newpieces()))
    print(tag,mode,h,now(),flush=True)
if __name__=='__main__':
    for p in sys.argv[1:]:compile1(*p.split('='))
