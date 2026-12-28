"""OPTIMAL-5 no-heuristic mode lifted to 384-byte public state and the current rules."""
from exactroot import *
import make2
V5=HOME.parent/'combat-optimal-5'
def source():
    # Preserve exact integer arithmetic and the independently implemented
    # reverse-menu certificate reader. Take game actions from tonight's rlib.
    with oracle()as m:
        code=(m.d/'math.rs').read_text('utf8')
    limb=code[:code.index('// Public combat state.')]
    vals=(V5/'value5.rs').read_text('utf8').split('// Reverse traversal')[0]
    verify=(V5/'certificate5.rs').read_text('utf8')
    main=(V5/'machine5.rs').read_text('utf8')
    vals=vals[:vals.index('    fn terminal(')]+"""
    fn terminal(&self,_s:State)->Bounds{unreachable!()}
    fn integrate(&mut self,m:Move,t:u8,credit:u8)->Result5<Bounds>{
        let key=(m.state,m.draw,t,credit,m.intents,m.after,m.turn);
        if let Some(&v)=self.table.get(&key){self.lookups+=1;return Ok(v)}
        if self.table.len()>=self.cap{return Err("memo")}
        let scale=if m.turn{self.deal_unit}else{self.roll_unit};
        let mut z=FREE;
        let (d,opts)=branches(&self.game,m,self.mode==1||self.mode==2);
        assert!(d>0 && scale%d as u128==0);
        for (y,w)in opts.into_iter().rev(){
            if !y.won(){
                let (r,_)=self.pick(y,t,credit)?;
                z.add(r,w as u128*(scale/d as u128))
            }
        }
        self.table.insert(key,z);
        Ok(z)
    }
"""+vals[vals.index('    fn edge('):]
    vals=vals[:vals.index('                if self.mode==3{')]+"""                UNPROVEN
"""+vals[vals.index('            }else{self.integrate(m,t-1'):]
    vals=vals.replace('Rc<Deal>', 'Rc<()>')
    main=main.replace('if cmd=="floor"{return floor5(game,s,&mut x)}','assert!(matches!(game.enemy,112|104) && s.x[121]==0);')
    main=main.replace('let mode:u8=num(&mut x);','let mode:u8=num(&mut x);assert!(mode<=2);')
    new='Move{state:s,cost:0,turn:false,incoming:0,after:TYPES,draw:0,intents:0}'
    return limb+'\nuse combat_math_engine::*;\nfn unit_one()->U{let mut v=ZERO;v.0[0]=1;v}\n'+vals+(verify+main).replace('Move::new(s)',new)
def build(label='truthA'):
    s=source();d=OUT/label;d.mkdir()
    save(d/'truth.rs',s.encode())
    lib=OUT/'v2/libcombat_math_engine.rlib'
    make2.b.compile_one(d,'truth',['--extern',f'combat_math_engine={lib}','truth.rs','-o','machine.exe'])
    save(d/'meta.json',dict(src=sha(s.encode()),binary=pin(d/'machine.exe'),library=pin(lib),engine=get('v2/build.json')['lib'],
       limbs=16,wide=True,opt={k:pin(V5/k)for k in ['value5.rs','certificate5.rs','machine5.rs','math5.py']}))
@contextmanager
def lifted(label='truthA'):
    m=kernel().Machine.__new__(kernel().Machine)
    m.d=OUT/label;m.meta=get(m.d/'meta.json')
    assert m.meta['binary']==pin(m.d/'machine.exe')and m.meta['src']==pin(m.d/'truth.rs')
    m.width=387
    m.p=subprocess.Popen([m.d/'machine.exe'],cwd=OUT,stdin=-1,stdout=-1)
    try:yield m
    finally:
        if m.p.poll()is None:m.close()
def adapt(r):
    g=projection(r)
    original=g.units
    def units(t,s=None):
        x,y,z=original(t,s)
        if (s or g.init)[3+24]==19:
            assert x==0 and z==1
            x,z=1,kernel().unit(g.n,5)
        return x,y,z
    g.units=units
    return g
def redo(label='truthA'):
    rows=oldrows()
    with lifted(label)as m,host()as u:
        for k,t in [('30210',3),('5777',4)]:
            g=compatible(m,u,rows[k]);s=g.init
            v=certificate(m,u,g,s,t,k+'redo'+label)
            print(k,summary(v))
def raw(label='truthA',timecap=5000000):
    rows=oldrows()
    with lifted(label)as m,host()as u:
        g=adapt(rows['30210'])
        for t in [2,3]:
            y=m.solve(g,g.init,t,limit=int(timecap),cap=450000)
            print(t,{k:l for k,l in y.items() if k in ['nodes','act','lo','up','stop','memo']})
            save('compare/redraw-'+str(timecap)+'-'+str(t)+'.json',y)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
