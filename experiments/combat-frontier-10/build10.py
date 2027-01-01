from lab10 import *
def build():
    verify('BASE')
    src=W9/'src/q3.rs';prev=get(W9/'bin/q3.json')
    assert digest(src)==prev['src'] and digest(W9/'bin/q3.exe')==prev['sha']
    s=src.read_text()
    # All cost-mode calls have live=false. Depth is a function of z.
    a='if live&&self.cache{self.now.insert(s,best);}'
    b='engine.complete,engine.reduced)\n        },\n        "visible"'
    assert s.count(a)==s.count(b)==1
    s=s.replace(a,'if self.plan[0]==116 || live&&self.cache {self.now.insert(s,best);}')
    s=s.replace(b,'''engine.complete,engine.reduced);
            if !engine.aborted && engine.plan[0]==116 {
                let mut stats=[0.;65];
                engine.bill9(Room{stock,g:body},engine.detail,1.,&mut stats);
                assert!((stats[..5].iter().sum::<f64>()-due).abs()<1e-7);
                print!("F");for v in stats{print!(" {v:.10}")}println!();
            }
        },
        "visible"''')+'\n'+(E/'flows.rs').read_text()
    new=W/'src/flows.rs';put(new,s.encode())
    out=H/'build/f8/flows.exe';assert not out.exists()
    args=prev['args'][:-3]+[str(new),'-o',str(out)]
    subprocess.run(args,check=True,env=dict(os.environ,PATH=str(BIN)+os.pathsep+os.environ['PATH']))
    log(H/'rust.json',dict(args=args,sha=digest(out),source=digest(new)))
    print(digest(out))
if __name__=='__main__':build()
