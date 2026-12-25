"""Stream the reachable upper witness as public-state/action records.
The cold evaluator uses independent physical enumeration, forced primitive actions,
and a different denominator. No values or branch weights are inputs to that reader.
"""
from cache4 import *
from cert4 import *
from stream4 import ctag,avail
def writer(tag):
    q=cached(tag)
    q=q.replace('struct Solver{','''struct Solver{
    out:Option<io::BufWriter<std::fs::File>>,emit:bool,seen:HashMap<[u8;34],()>,''')
    q=q.replace('Self{a,slabs:', 'Self{a,out:None,emit:false,seen:HashMap::default(),slabs:')
    q=q.replace('assert!(matches!(g.i,7|19));','''if self.emit{
            let k=key(t,g,b,Z,0,0);
            if self.seen.insert(k,()).is_none(){
                let a=self.a;
                let rows=self.draw.entry((b,g.f)).or_insert_with(||Rc::new(hands(a,g.f,b))).clone();
                for &(h,r,_)in &rows.1{self.pick(t,g,h,r,3,0,None);}
            }
            return WIN
        }
        assert!(matches!(g.i,7|19));''')
    q=q.replace('let mut best=MAX;', '''if self.emit{
            let k=key(t,g,b,h,e,d);
            if self.seen.insert(k,()).is_none(){
                self.emit=false;
                let (value,o)=self.pick(t,g,h,b,e,d,None);
                self.emit=true;
                assert!(value.u!=INF&&o.word!=0);
                self.out.as_mut().unwrap().write_all(&k).unwrap();
                self.out.as_mut().unwrap().write_all(&u16::try_from(o.word).unwrap().to_le_bytes()).unwrap();
                self.edge(t,o,h,b,e);
            }
            return (WIN,Out::default())
        }
        let mut best=MAX;''')
    q=q.replace('if x[0]!=0{dp=', 'if x[0]==1{dp=')
    q=q.replace('let mut full=Vec::new();','''if x[0]==4{
            if z.out.is_none(){z.out=Some(io::BufWriter::new(std::fs::File::create_new(std::env::args().nth(1).unwrap()).unwrap()))}
            z.emit=true;
            if x.len()==24{z.pre(t,g,b);}else{z.pick(t,g,x[24..34].try_into().unwrap(),b,x[34],x[35],None);}
            z.out.as_mut().unwrap().flush().unwrap();
            z.emit=false;
            println!("{}",z.seen.len());io::stdout().flush().unwrap();continue
        }
        let mut full=Vec::new();''')
    return q+KEY
KEY="""
fn key(t:u8,g:G,b:B,h:B,e:u8,d:u8)->[u8;34]{
    let mut k=[0;34];
    k[..12].copy_from_slice(&[t,g.i,g.h[0],g.h[1],g.v[0],g.v[1],g.m,g.s,g.w,g.q[0],g.q[1],g.f]);
    k[12..22].copy_from_slice(&b);k[22..32].copy_from_slice(&h);k[32]=e;k[33]=d;k
}
"""
def auditor(tag):
    q=source4('b'+tag[1:])
    q=q.replace('struct Reader{','''struct Reader{
    forced:HashMap<[u8;34],u16>,used:HashMap<[u8;34],()>,''')
    q=q.replace('Self{a,nd,base','''let mut forced=HashMap::default();
    let bytes=std::fs::read(std::env::args().nth(1).unwrap()).unwrap();assert_eq!(bytes.len()%36,0);
    for record in bytes.chunks_exact(36){
        let k:[u8;34]=record[..34].try_into().unwrap();
        let p=u16::from_le_bytes([record[34],record[35]]);
        assert!(forced.insert(k,p).is_none());
    }
    Self{forced,used:HashMap::default(),a,nd,base''')
    q=q.replace('report:bool)->Both','report:bool,tail:u16)->Both')
    q=q.replace('self.visits+=1;', '''self.visits+=1;
    let path=if tail>0{tail}else{
        let k=key(t,g,b,h,e,d);self.used.insert(k,());self.forced[&k]
    };
    assert!(path!=0);
    let shift=12-4*(path.leading_zeros()/4);
    let play=path>>shift;let more=path&((1<<shift)-1);''')
    q=q.replace('let (mut y,damage)=advance(g,d);','if play==6{assert_eq!(more,0);let (mut y,damage)=advance(g,d);')
    q=q.replace('if e==0{return q}','return q}')
    q=q.replace('self.edges+=1;', '''let code=[1,5,3,0,7,9,11,13,14,15][j]+if atk>0{k as u16}else{0};
            if code!=play{continue}
            self.edges+=1;''')
    q=q.replace('if next.h!=[0,0]{','''assert_eq!(more==0,id==9||id==10||next.h==[0,0]);
            if next.h!=[0,0]{''')
    q=q.replace('after,false)','after,false,more)').replace('0,true)','0,true,0)').replace(',false);',',false,0);').replace(',false),',',false,0),')
    q=q.replace('q=q.min(v)','return v').replace('    q\n }\n}', '    panic!("forbidden action")\n }\n}')
    q=q.replace('io::stdout().flush().unwrap();\n    }\n}', '''io::stdout().flush().unwrap();
    }
    let z=reader.unwrap();assert_eq!(z.used.len(),z.forced.len());
}''')
    assert 'z.used.len()' in q and 'forbidden action'in q
    return q+KEY
def compile_graph(tag):
    f=K/f'build/{tag}.rs';put(f,(writer(tag)if tag[0]=='w'else auditor(tag)).encode())
    compile_fast(tag,str(f.with_suffix('')))
if __name__=='__main__':
    for tag in sys.argv[1:]:compile_graph(tag)
