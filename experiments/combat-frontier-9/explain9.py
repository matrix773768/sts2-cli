from supply9 import *
from lock_f9 import MAIN
import fractions
CS=(21,22,38,64,73,92)
def build():
    verify('RANK')
    spec=get(EXE.with_suffix('.json'))
    src=(W/'src/q3.rs').read_text()
    call='''let due=engine.pre(Room{stock,g:body},engine.detail);'''
    assert src.count(call)==1
    src=src.replace(call,call+'''
              assert!(!engine.aborted);engine.limit=0;
              let mut bill=[0.;5];engine.bill9(Room{stock,g:body},engine.detail,1.,&mut bill);
              assert!((bill.iter().sum::<f64>()-due).abs()<1e-7,"{:?} {}",bill,due);
              println!("B {} {} {} {} {}",bill[0],bill[1],bill[2],bill[3],bill[4]);
              ''')+(E/'trace9.rs').read_text()
    target=W/'src/trace.rs';out=W/'bin/trace.exe';put(target,src.encode());assert not out.exists()
    args=spec['args'][:-3]+[str(target),'-o',str(out)]
    subprocess.run(args,cwd=E,env=dict(os.environ,PATH=str(BIN)+os.pathsep+os.environ['PATH']),check=True)
    log(W/'bin/trace.json',dict(args=args,source=digest(target),exe=digest(out)))
def trace():
    verify('FINAL');traces=[];records=[];cases=[]
    with closing(Client())as pipe:
        for n in CS:
            res=get(W/f'paired/{n}.gz');m=res['plan'];o=m['o'];s=get(W/f'fixed/{n}.gz')
            d=get(U/'measure/Plan'/(o['id']+'.gz'))
            capture=d['capture'][str(o['step'])]
            for pick in ['D0E0','D1E1']:
                a=m['best'][pick]
                actual=[q for q in res['trials'] if q['a']==a]
                tcost=lambda l,r:st.mean(sum(w for j,w in v['paid'].items()if l<=int(j)<r)for v in actual)
                cases.append(dict(n=n,id=o['id'],pick=pick,ix=a,hp=st.mean(z['hp']for z in actual),wins=sum(z['hp']>0 for z in actual),
                  now=tcost(0,1),first=tcost(1,2),second=tcost(2,3),third=tcost(3,4),fourth=tcost(4,5),later=tcost(5,999),total=tcost(0,999),
                  **{k:s[k]['values'][a] for k in s}))
                for arm in ('D0E0','D1E0','D0E1','D1E1'):
                    for c,col in enumerate(capture):
                        y=col[a];b=y['bound']
                        if y['hp']!=None:continue
                        prev=s[arm]['worlds'][c][a]
                        assert prev['score']!=None
                        pipe.memo.clear()
                        quote=estimate(pipe,y,MAIN if arm[1]=='1'else OFF,'both'if arm[-1]=='1'else 'off')
                        assert quote['wire']==prev['wire']
                        req=next(iter(pipe.memo))
                        data=subprocess.check_output([W/'bin/trace.exe'],input=req.encode()).decode().splitlines()
                        assert data[-3][0]=='B' and abs(float(data[-2].split()[1])-prev['due'])<1e-8
                        bill=list(map(float,data[-3].split()[1:]))
                        hands=[]
                        for line in data[:-3]:
                            _,bag,rest,wt,cost,act,paid=line.split()
                            hands.append(dict(h=int(bag),rest=int(rest),mass=float(wt),cost=float(cost),word=int(act),now=int(paid)))
                        assert abs(sum(h['mass']*h['cost']for h in hands)-prev['due'])<1e-7
                        q=p.decode(b)[0]
                        assert abs(sum(h['mass']for h in hands)-1)<1e-9
                        records.append(dict(n=n,pick=pick,arm=arm,ix=a,c=c,request=req,hands=hands,desc=q))
                        traces.append(dict(n=n,pick=pick,arm=arm,ix=a,c=c,player=b['hp'],target=q['hp'][0],forecast=' '.join(str(f[0])for f in prev['calendar']),
                                wake=prev['wake'][0],hands=len(hands),value=prev['score'],**{'p'+str(i+1):v for i,v in enumerate(bill)}))
    table('TRACE',traces);table('CASES',cases);log(W/'decisions.gz',records)
def actual():
    from host9 import h,subset
    from swap_f6 import paired
    h.setup();answers=[]
    players={r['id']:b for r,b in subset('reserve')}
    with closing(h.port.Paired())as ob:
        for n in CS:
            x=get(W/f'paired/{n}.gz');m=x['plan'];o=m['o'];b=players[o['id']];j=o['step']
            for arm in ('D0E0','D1E1'):
                a=m['best'][arm];z=next(t for t in x['trials']if t['u']==0 and t['a']==a)
                path=o['prefix']+z['tape']
                f=paired(ob,b,path,j,z['key'])
                assert h.sig(f[-1])==z['finish']
                issued=[frame['detail'][id]for frame,id in zip(f[j:],o['words'][a])]
                answers.append(dict(n=n,arm=arm,ix=a,commands=' > '.join(issued),root=f[j]['board']['hp'],sample=z['hp']))
                log(W/'example'/f'{n}-{a}.gz',f)
                print(n,a,issued)
    table('COMMANDS',answers)
if __name__=='__main__':{'build':build,'trace':trace,'actual':actual}[sys.argv[1]]()
