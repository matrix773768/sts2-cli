from link import *
def pages():
    f=A4/'source/src/public.rs';assert digest(f)==nine.get('build/a4/inputs.json')['src']['src/public.rs']
    x=f.read_text()
    body=x[x.index('pub fn board('):x.index('\n}',x.index('pub fn board('))+2]
    body=once(body,'pub fn board(','pub fn thin(')
    body=body[:body.index('    let mut bag')]+body[body.index('    Board {'):]
    for name in ('hand','discard','exhaust','play','top','bottom','bag'):
        import re
        body,n=re.subn('        '+name+': [^\\n]+','        '+name+': vec![],',body);assert n==1
    return (HOME/'pages.rs').read_text()+'\n'+body+'\n'+x[x.index('fn relic_counter('):x.index('\n}',x.index('fn relic_counter('))+2]+'\n'
def make():
    v=variant()
    v['pages.rs']=pages()
    v['tree9.rs']=once(v['tree9.rs'],'mod draw;','mod draw;mod pages;')
    v['draw.rs']=once(once(v['draw.rs'],'fn combine(','pub fn combine('),'pub flags:u32,','pub bank:pages::Bank,pub flags:u32,')
    s=v['nn9.rs']
    b=s[s.index('fn typed_facts('):]
    b=once(b,'fn typed_facts(','fn pages_facts(')
    b=b[:b.index('hand:&[CardFact]')]+'s:&State)->Facts{\n'+b[b.index('    assert!(z["terminal"]'):]
    b=b[:b.index('    for (i,k) in hand')]+'''    pool.from_zones(s,&mut r);
'''+b[b.index('    let q=&z["choice"]'):]
    b+='''
pub fn pageprice(pool:&mut Share,s:&State,kind:&str,source:&str,target:i32,due:i32)->(f64,f64){
    let b=pages::thin(s);let m=memory(s,due);
    let r=pages_facts(&json!(b),&m,kind,source,target,pool,s);
    if pool.on(CHECK){
        let e=native_facts(&json!(board(s)),&m,kind,source,target);
        assert!(e.rows==r.rows&&e.flags==r.flags&&e.holes==r.holes&&e.defs==r.defs);
        pool.n[16]+=1;
    }
    let (p,a)=NET.get().unwrap().predict(&r,true,false);
    assert!(p.is_finite()&&a.is_finite());(p as f64,a as f64)
}
'''
    v['nn9.rs']=s+'\n'+b
    s=v['e58.rs']
    s=once(s,'let view=board(&p.s);','let view=w.share.view(&p.s);')
    s=once(s,'b=board(&cur.s);','b=w.share.view(&cur.s);')
    s=once(s,'if w.share.on(draw::DIRECT){','if w.share.on(pages::PAGES){nn9::pageprice(&mut w.share,&y.pos.s,kind,src,target,due)}else if w.share.on(draw::DIRECT){')
    # Extra endings run only as an independent diagnostic. Freeze all original proposals first.
    s=once(s,'for (j,style) in starts{','''let mut follow=Vec::new();
 let mut todo=starts.into_iter();let mut tail=false;let mut variant=0;
 loop{
  let (j,style)=if !tail&&acts.len()<width{if let Some(t)=todo.next(){t}else{tail=true;continue}}
  else{
    if depth!=0||!w.share.on(pages::SUFFIX){break}
    if variant==0{
        let best=acts.iter().filter(|a:&&Front|!a.terminal&&a.seq.len()>=2).min_by(|a,b|a.base.total_cmp(&b.base));
        let Some(a)=best else{break};
        follow.push((a.seq[0],1));follow.push((a.seq[0],2));variant=1;
    }
    let Some(t)=follow.pop()else{break};w.share.n[27]+=1;tail=true;t
  };''')
    s=once(s,'  if acts.len()==width{break}', '  let extra=tail;')
    s=once(s,'acts.push(Front{','if extra{w.share.n[28]+=1;}acts.push(Front{')
    v['e58.rs']=s
    return v
if __name__=='__main__':compile_bin(sys.argv[1],make())
