from cm2 import HERE
from builder import one,splice
from pathlib import Path
def tune(s,opt):
    switches=opt.split(',')
    flags={'MEMO':'memo','LEAF':'leaf','DIRECT':'direct','DP2':'dp','GROUP':'counts','PLAIN':'plain','TRACE':'trace'}
    flags['PROVE']='prove'
    assert set(switches)<=set(flags.values())
    pre=''.join(f'const {name}:bool={str(v in switches).lower()};\n'for name,v in flags.items())
    s=one(s,'struct Engine{','struct Engine{book:Book,')
    s=one(s,'let mut engine=Engine{game,','let mut engine=Engine{book:Book::new(&game,s),game,')
    s=one(s,'self.terminal(x)','self.leaf2(x)')
    s=one(s,'let key=(s,n,t,credit,m.intents,m.after,m.turn);','let key=(s,n,t,credit,m.intents,m.after,m.turn);if TRACE{self.book.chance_seen.insert(key,true);}')
    s=one(s,'let (b,_)=self.pick(y,t,credit)?;','if TRACE{self.book.c[8]+=1}let (b,_)=self.pick(y,t,credit)?;')
    s=one(s,'let (r,_)=self.pick(y,t,credit)?;','if TRACE{self.book.c[8]+=1}let (r,_)=self.pick(y,t,credit)?;')
    s=splice(s,'    fn pick(&mut self,s:State,t:u8,r:u8)','    fn collect(', '}\n'+pre+(Path(__file__).parent/'accelerate.rs').read_text('utf8')+'\nimpl Engine{')
    s=one(s,'match query(&line.unwrap()){','let text=line.unwrap(); if text=="stats"{LAST.with(|c|println!("{}",c.get().iter().map(|x|x.to_string()).collect::<Vec<_>>().join(" ")));io::stdout().flush().unwrap();continue}match query(&text){')
    return s
