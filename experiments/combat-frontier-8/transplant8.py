"""Reopen F2b public T menus. Preselect by build, phase and state ID alone.
Never send master, T values, candidate true prices or outcomes to a policy."""
from lab8 import *
B2=ROOT/'combat-frontier-2b'
OLD=B2/'transport2/bring.exe'
REGISTER=D.parent/'combat-frontier-2b/LOCK-TRANSPORT.json'
CELLS8=(15,14,19,18,23,20,24,21)
def source(a):return B2/'op4'/f'Q-{a:02}.gz'
def load(a):
    p=source(a)
    assert digest(p)==get(p.with_suffix('.ok'))['sha']
    import orjson
    with gzip.open(p)as f:
        hdr=orjson.loads(next(f))
        menus={};times=Counter()
        for s,m,num,z,off,j,w,c,dead,opts,planned in hdr['events']:
            if m!='T':continue
            assert w in opts
            words=[w]+[x for x in opts if x!=w]
            assert menus.setdefault(j,words)==words
            times[j]+=1
        for ln in f:
            row=orjson.loads(ln);j=row[0]
            if j not in menus:continue
            _,z,(g,h,b,e,d),_,lo,hi,_,_,actions=row
            assert lo==hi
            true={w:F(l)-F(lo)for w,c,l,r in actions if l==r}
            yield j,z,(tuple(g),tuple(h),tuple(b),e,d),menus[j],times[j],true
def lock():
    assert get(REGISTER)['hashes'][OLD.relative_to(ROOT).as_posix()]==digest(OLD)
    pin('RETURN',dict(role='post-lock diagnosis only. F2b eight T panels, exactly same words including old T anchor first.',
       strata='8 smallest SHA256(return8-build-index) per build and stratum: first 2 turns both; later both; one alive. No overlap. No reward selection.',
       variants='Recompute legacy split and refresh at 12 worlds. F8 exact stock and active reveal of one hand, 2 conditional steps, 24 horizon, exact pressure. F8 cheap 2 strata 4 horizons first with real pressure then native stress. Keep same physical prefix distribution.',
       metric='local expected opportunity cost at the first hidden boundary under optimal continuation, not accumulated whole-battle loss. Tie within 1e-8 in T menu order.'),
       [E/'transplant8.py',E/'public8.py',D/'M_LOCK.json',REGISTER,OLD]+[source(a).with_suffix('.ok')for a in CELLS8])
def compile_child():
    spec=get(W/'bin/proto.json')
    for k,v in spec['src'].items():assert digest(E/k)==v
    # Standard wire with a persistent policy instance shared across same-law queries.
    src=(E/'feed.rs').read_text()
    a=src.index('    match mode{');b=src.index('    assert!(fields.next()',a)
    body=src[:a]+'''    assert_eq!(mode,"multiple");
    loop {
        let Some(form)=fields.next() else{break};
        let stock=Stock{a:next!(),b:next!(),top:0,bot:0};
        let body=Body{hp:[next!(),next!()],v:[next!(),next!()],power:next!(),z:next!()};
        let due=if form=="turn" {
            engine.pre(Room{stock,g:body},engine.detail)
        }else{
            let h=next!();
            let mut s=engine.open(body,h,stock);
            s.e=next!();s.d=next!();s.shield=[next!(),next!()];
            engine.pick(s,engine.detail,true).value
        };
        assert!(!engine.aborted);
        println!("{due:.14}")
    }
'''+src[b:]
    src0=(E/'core.rs').read_text().replace('include!("feed.rs");',body)
    for p in ['joint','allocation','stock']:
        src0=src0.replace('include!("'+p+'.rs");',(E/(p+'.rs')).read_text())
    put(W/'src/multiple.rs',src0.encode())
    flags=spec['flags'];extra=W/'bin/multiple.exe'
    assert not extra.exists()
    subprocess.run(flags[:-3]+[str(W/'src/multiple.rs'),'-o',str(extra)],check=True,cwd=E,
      env=dict(os.environ,PATH=str(BIN)+os.pathsep+os.environ['PATH']))
    log(W/'bin/multiple.json',dict(hash=digest(extra),source=digest(W/'src/multiple.rs')))
def price(a,data,mode):
    from price8 import op,pack
    from public8 import scenario
    import wire8 as w
    active=defaultdict(dict);parts=[]
    for j,z,state,words,visits,true in data:
        cand={}
        for word in words:
            actions=[op.ACT[int(u,16)]for u in format(word,'x')]
            fee,out,n,used=op.boundary(a,*state,actions)
            assert used==len(actions)
            edges=[]
            for change,g,b,h,e,d,m in out:
                t=z+change
                first=w.sea(t+1)[-1]
                if mode=='exact':p=w.sea(24)
                elif mode=='two':p=w.sea(t+4)
                else:
                    due=tuple(x if g[1+i]else 0 for i,x in enumerate(first[:2]))+first[2:]
                    p=w.sea(t)+scenario(dict(hp=g[1:3]),due,4)
                tag=tuple(p)
                rec=('turn'if change else 'act',pack(op.active(a,g[-1])),pack(b),*g[1:5],2*(g[-1]//3),t)
                if not change:rec+=pack(h),e,d,*g[8:10]
                active[tag][rec]=None
                edges.append((tag,rec,m/n))
            cand[word]=(fee,edges)
        parts.append(cand)
    for p,vals in active.items():
        s=w.line(w.DUAL,p,(1,1),0,0,vanish=63<<18,tail=.9 if mode=='exact'else .16,
             fixed=3 if mode=='exact'else 0,samples=0 if mode=='exact'else 2,mode='multiple',
             extra=[z for line in vals for z in line])
        result=subprocess.check_output([W/'bin/multiple.exe'],input=s.encode()).split()
        assert result[-1]==b'.'and len(result)==len(vals)+1
        for k,v in zip(vals,result):vals[k]=float(v)
    return [[fee+sum(active[p][k]*wt for p,k,wt in edges)for fee,edges in q.values()]for q in parts]
def run(a):
    from duolive import vector
    guard();samples=defaultdict(list);count=total=0
    for x in load(a):
        j,z,state,words,visits,_=x
        key=('open'if z<2 else 'late')if min(state[0][1:3])else 'one'
        count+=1;total+=visits
        samples[key].append((hashlib.sha256(f'return8-{a}-{j}'.encode()).digest(),x))
    sel={x[1][0]:k for k,r in samples.items()for x in sorted(r)[:8]}
    data=[x for k,r in samples.items()for _,x in sorted(r)[:8]]
    cases=[]
    for j,z,st0,words,visits,true in data:
        cases.append(' '.join(map(str,[(1<<48)+(a<<32)+(j<<10),*vector(z,st0),*words])))
    lines=subprocess.check_output([OLD,str(a)],input=('\n'.join(cases)+'\n').encode()).splitlines()
    refs={}
    for n in [12,360]:
        p=B2/f'transport2/{a}-{n}.gz'
        assert get(p.with_suffix('.ok'))['sha']==digest(p)
        for j,words,values in get(p):
            if j in sel:refs[j]=words,values
    out=[];record=[]
    vals={k:price(a,data,k)for k in ['exact','two','stress']}
    for i,(j,z,state,words,visits,true)in enumerate(data):
        v=list(map(float,lines[i].split()))
        assert words==refs[j][0]and v==[k for col in refs[j][1]for k in col]
        item={k:q[i]for k,q in vals.items()}
        item.update(split=v[2::13],refresh=v[1::13],menu=[float(true[u])for u in words])
        value=dict(a=a,j=j,z=z,phase=sel[j],visits=visits,n=len(words),T=float(true[words[0]]))
        for k,u in item.items():
            pos=next(i for i,c in enumerate(u)if c<min(u)+1e-8)
            value[k]=float(true[words[pos]])
            value[k+'Ix']=pos
        out.append(value)
        record.append(dict(j=j,state=state,words=words,values=item))
    log(W/'return'/f'{a}.gz',dict(a=a,records=record,count=count,total=total,rows=out))
    print(a,count,total,len(out),flush=True)
def main():
    import price8
    verify('RETURN');verify('EXTEND')
    for a in CELLS8:
        if not (W/'return'/f'{a}.gz').exists():run(a)
        tick('return')
    all0=[r for a in CELLS8 for r in get(W/'return'/f'{a}.gz')['rows']]
    table('RETURN',all0)
    print({k:st.mean(r[k]for r in all0)for k in ('T','refresh','split','exact','two','stress','menu')})
if __name__=='__main__':
    if sys.argv[1]=='lock':lock()
    elif sys.argv[1]=='build':compile_child()
    else:main()
