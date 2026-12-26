"""Specialize the checked q1 source. Refuse silent splice failures."""
from probe3 import *
def expanded():
    src=q1()
    def one(old,new):
        nonlocal src
        assert src.count(old)==1,old
        src=src.replace(old,new)
    def span(a,b,text):
        one(src[src.index(a):src.index(b,src.index(a))],text)
    span('fn deck(', 'fn sub(', '')
    span('fn fresh(', 'fn comb(', '')
    one('assert_eq!(H%den,0);','')
    span('// Positive-cost','fn advance(','''#[derive(Copy,Clone,Debug,Default)]
struct Out{g:G,c:u8,word:u32,need:B,reveal:bool,e:u8,d:u8}
'''+(H3/'program.rs').read_text()+'\n')
    one('let mut incoming=0;', 'g.f&=2;let mut incoming=0;')
    one('model:u8, left:u64','model:u8, hp:u8, left:u64')
    one('opts:HashMap<(G,u8,u8),Menu>','opts:HashMap<(G,u8,u8,u8),Menu>')
    one('let h=n[4]as f64;let bonus=(n[5]+n[7])as f64;', 'let h=0.;let bonus=n[7]as f64;')
    one('2.5*(g.f/3)as f64','2.2*(g.f&2)as f64+0.7*n[5]as f64')
    one('(b[4]as f64*5./count-0.4*h)*12.+','')
    one('(g,n,b[0],b[4])','(g,n,b[0],0)')
    one('fn menu(&mut self,g:G,e:u8,d:u8)->Menu','fn menu(&mut self,g:G,e:u8,d:u8,mask:u8)->Menu')
    one('self.opts.entry((g,e,d))','self.opts.entry((g,e,d,mask))')
    one('self.program.emit(g,e,d,0,Z,&mut r);','self.program.emit(g,e,d,0,Z,&mut r,mask,0);')
    span('let j=if o.word%16','let n=p.iter()', 'let p=midpool(self.a,o.g.f,kept,b);\n            ')
    one('let list=self.menu(g,e,d);','''let mut mask=h[4]|(h[5]<<1)|(h[8]<<3)|(h[9]<<4);
        if self.visits==1&&self.hp<=3{mask&=!8}
        let list=self.menu(g,e,d,mask);''')
    one('if o.reveal && o.word>=16 && b!=Z && o.need[2]==0 && o.need[8]==0{continue}', '''if o.reveal && o.word>=16 && b!=Z && o.need[2]==0 && e>0{continue}''')
    one('assert_eq!(x.len(),37);','assert!(x.len()==38||x.len()==39);')
    one('z.left=budget;', 'z.hp=x[37];z.left=budget;')
    one('let (v,p)=z.pick','''if x.len()==39{
            z.program.probe(z.a,g,x[24..34].try_into().unwrap(),x[14..24].try_into().unwrap(),x[34],x[35],x[37],x[38]as u32);continue
        }
        let (v,p)=z.pick''')
    one('if data=="clear"', '''if data=="size"{
            use std::mem::size_of as bytes;
            println!("{} {} {} {} {} {}",bytes::<G>(),bytes::<Out>(),bytes::<Program>(),bytes::<(u8,G,B)>(),bytes::<(G,u8,u8,u8)>(),bytes::<(G,u8,u8,u8)>());
            io::stdout().flush().unwrap();continue
        }
        if data=="clear"''')
    return focus(src,'self.model==4')
def streamlined():
    src=expanded()
    # Move Defends ahead of ordinary attacks and order adjacent different-target
    # Strikes. Blood before a non-reveal must make otherwise unusable energy.
    src=src.replace('if k==8 && len>0', 'if k==1 && spent[0]+spent[2]+spent[5]>0{continue}\n            if k==8 && len>0')
    src=src.replace('let (y,left,guard,c)=Self::apply','if code==1 && j==0 && (prefix>>4)&15==2{continue}\n                let (y,left,guard,c)=Self::apply')
    src=src.replace('out.push(Out{g:next','if paid==0 || e<2 {out.push(Out{g:next').replace('reveal:false,e:0,d:0});','reveal:false,e:0,d:0});}')
    src=src.replace('if self.visits==1&&self.hp<=3','if self.visits==1&&self.hp<=3 || h[7]==0 && h[0]+h[1]+2*h[2]+h[5]+h[9]<=e')
    # Filter unaffordable reveal prefixes at template generation, with an
    # independent bit for midturn shuffle to preserve kept-card membership.
    src=src.replace('let list=self.menu(g,e,d,mask);','if b==Z||e==0{mask|=32}let list=self.menu(g,e,d,mask);')
    src=src.replace('let mut need=spent;', 'if k==7 && len>0 && mask&32==0 && spent[2]==0{continue}\n            let mut need=spent;')
    return src
if __name__=='__main__':
    tag=sys.argv[1]
    gen3(tag,{'x1':expanded,'x2':streamlined}[tag]())
