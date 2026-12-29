"""Optional, separately tested DRAW-1 endpoint features, and residual quote repair."""
from generate import *
def transfer(v):
    sys.path.insert(0,str(PRIOR))
    import second
    m=second.make()
    assert m['nn9.rs'].startswith(v['nn9.rs'])
    v['nn9.rs']=m['nn9.rs']
    v['pages.rs']=m['pages.rs']
    d=m['draw.rs']
    v['draw.rs']=d[:d.index('pub fn event(')]
    v['tree9.rs']=once(v['tree9.rs'],'mod nn9;','mod nn9;mod pages;mod draw;')
    v['kernel9.rs']=once(v['kernel9.rs'],'pub struct After{','#[derive(Clone)]pub struct After{')
    w=v['wide12.rs']
    w=once(w,'pub struct Store{','pub struct Store{pub bank:draw::Share,')
    w=once(w,'Store{states:', '''let mut bank=draw::Share::default();
    if crate::math12::solver::draw_bits()&256!=0{bank.flags=512|8|1|if inspect{32}else{0};}
    Store{bank,states:''')
    w=once(w,'let net=nn9::price(','''let net=if self.bank.flags!=0{
        nn9::pageprice(&mut self.bank,&y.pos.s,kind,src,target,if kind=="draw"{y.law.due.max(1)}else{-1})
    }else{nn9::price(''')
    w=once(w,'}else{-1});\n                    self.w.net_ns','}else{-1})};\n                    self.w.net_ns')
    s=(PRIOR/'link.py').read_text()
    b=s[s.index('w.share.n[13]'):s.index("'''",s.index('w.share.n[13]'))]
    b=b.replace('w.share','self.bank').replace('edge(w,','edge(&mut self.w,').replace('w.fuel','self.w.fuel').replace('None,fee','None,0.')
    w=once(w,'let mut starts=', '''let shared=self.bank.flags!=0;
    let mut cache=Vec::<(Vec<usize>,After,u64)>::new();
    let mut starts=''')
    w=once(w,'let y=edge(&mut self.w,&cur,&op,None,0.)?;',b)
    v['wide12.rs']=w
def more(v):
    v=patch(v)
    transfer(v)
    w=v['wide12.rs']
    w=once(w,'pub struct Store{','pub struct Store{pub gaps:std::collections::HashMap<usize,Vec<GapD>>,pub cuts:Vec<V>,pub mode_d:u64,')
    w=once(w,'Store{bank,','Store{mode_d:crate::math12::solver::draw_bits(),cuts:vec![],gaps:Default::default(),bank,')
    w=once(w,'let mut rem=0.;','''let mut rem=0.;
    if self.mode_d&8!=0 && idx<15{
        self.gaps.insert(idx,slices.clone());
    }''')
    w=once(w,'out.retain(|r|r.p>0.);','''if out.iter().any(|r|r.p<=0.){self.gaps.remove(&idx);}
    out.retain(|r|r.p>0.);''')
    w=once(w,'let r=a+(b-a)*[0.4631','let r=a+(b-a)*if self.mode_d&512!=0{[0.6931,0.2171,0.7823,0.3151][k%4]}else{[0.4631')
    w=once(w,'0.6151][k%4];','0.6151][k%4]};')
    v['wide12.rs']=w+(HOME/'open.rs').read_text()
    x=v['math12.rs']
    x=once(x,'pub(crate) fn draw_width()', '''pub(crate) fn draw_bits()->u64{opt_d("D2",0)}
pub(crate) fn draw_width()''')
    x=once(x,'if self.cfg.mode>=6{self.allocate();return}', '''if self.flags_d&8!=0{self.focus_d();}
    if self.cfg.mode>=6{self.allocate();return}''')
    x=once(x,'let src=self.safer(a.id,src)?;', '''let src=if i==0&&self.flags_d&64!=0{a.id}else{self.safer(a.id,src)?};''')
    x=once(x,'fn log_d(&self,index:u64','fn log_d(&mut self,index:u64')
    x=once(x,'let root=&self.nodes[0];\n        let frozen=', '''let outer=self.first.elapsed().as_nanos();
        let book=self.prices_d();
        let root=&self.nodes[0];
        let frozen=''')
    x=once(x,'"counter":self.count_d,','''"counter":self.count_d,"outer":outer,"book":book,
            "cuts":self.pool12.as_ref().map(|v|&v.cuts),"share":self.pool12.as_ref().map(|v|v.bank.audit()),''')
    x=once(x,'pub(crate) fn draw_bits()', (HOME/'focus.rs').read_text()+'\n'+(HOME/'price.rs').read_text()+'\npub(crate) fn draw_bits()')
    v['math12.rs']=x
    return v
if __name__=='__main__':build(sys.argv[1],more(inputs()))
