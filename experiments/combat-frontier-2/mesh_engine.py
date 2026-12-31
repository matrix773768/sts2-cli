"""Build a coarser price grid; all immediate payment, commitment and play code is identical."""
from pair_report import *
from instrument import build
def make(step):
    name='grid'+str(step)
    lock=read(D/'LOCK-DUAL.json')
    def src(k):
        p=E/(k+'.rs')
        assert digest(p)==lock['sha256'][p.relative_to(R.parent).as_posix()]
        return p.read_text('utf8')
    main=src('duo')
    value=src('surface')
    value=(E/'mesh.rs').read_text('utf8').replace('const STRIDE:usize=3;',f'const STRIDE:usize={step};')+value[value.index('#[derive(Default)]'):value.index('fn layer')]+value[value.index('impl PairActor'):]
    act=src('pair_act')
    edits=[
        ("b'D'|b'M'","b'D'|b'M'|b'A'|b'B'|b'C'"),
        ('arm:String,flat:bool,','arm:String,flat:bool, band:Option<f64>, visits:u64, refined:u64,'),
        ("flat:tag[0]==b'M',","""flat:tag[0]==b'M',band:match tag[0]{b'A'=>Some(1.0),b'B'=>Some(2.5),b'C'=>Some(0.35),_=>None},"""),
        ('(k/SIDE+k%SIDE)as f64*0.9','((k/SIDE+k%SIDE)*STRIDE)as f64*0.9'),
        ('self.far(g.z,g.v,g.f)[coord(g.hp)]','projection(&self.far(g.z,g.v,g.f),g.hp)'),
        ('let mut best=Choice','let selective=live && depth==1 && self.band.is_some();let mut second=1e10f64;\n        let mut best=Choice'),
        ('if now>best.quote{continue}', 'if now>best.quote && !selective{continue}'),
        ('if live{self.detail}else{depth-1}', 'if live{depth}else{depth-1}'),
        ('if better(&cand,&best,s){best=cand}', 'if better(&cand,&best,s){second=best.quote;best=cand}else{second=second.min(cand.quote)}'),
        ('assert!(best.quote<1e8);','''assert!(best.quote<1e8);
        if selective{
            self.visits+=1;
            if second-best.quote<=self.band.unwrap(){
                self.refined+=1;
                return self.choose(s,2,true)
            }
        }'''),
        ('let val=self.choose(s,self.detail,true);','let val=self.choose(s,if self.band.is_some(){1}else{self.detail},true);')]
    for x,y in edits:
        assert act.count(x)==1,x
        act=act.replace(x,y)
    score=src('pair_score')
    assert score.count('let o=')==0 or 'fn pair_bench'in score
    score=score.replace('pilot_duo(&mut actor,hp,d,level)','pilot_duo(&mut actor,hp,d,level);println!("COUNTS,{},{},{},{},{},{}",m,hp[0],hp[1],actor.visits,actor.refined,actor.decisions.len())')
    for k,x in zip(['plan','fast','surface','pair_act','pair_score'],[src('plan'),src('fast'),value,act,score]):
        old=f'include!("{k}.rs");'
        assert main.count(old)==1
        main=main.replace(old,x)
    p=W/(name+'.rs')
    if p.exists():assert p.read_text('utf8')==main
    else:p.write_text(main,'utf8')
    if not (W/(name+'.exe')).exists():build(name,p)
    return name
def pilot(step,count=1):
    exe=make(step)
    data=[]
    for i,a in devpairs:
        methods='D21,D20,D10,D11'if step==1 else 'D21,D20,D10,D11,A21,B21,C21'
        hp=','.join(pairhp(i,a)[:count])
        path=namepath(exe+f'pilot{count}','flow',i,a)
        raw=execute(exe,'flow',i,a,24,13,0,methods,path,hp)
        stats=readscore(raw,i,a,13)
        old=rows(W/'dual-roots.csv')
        counts=[x for x in csv.reader(raw.splitlines())if x[0]=='COUNTS']
        timing=execute(exe,'bench',i,a,24,13,4,methods,namepath(exe+f'pilot{count}','bench',i,a),hp)
        for x,y in zip(stats,counts,strict=True):
            m=x['arm']
            assert [m,x['x'],x['y']]==y[1:4]
            x.update(step=step,visits=int(y[4]),refined=int(y[5]),memoized=int(y[6]))
            x['ms']=statistics.mean(int(z[7])/1e6 for z in csv.reader(timing.splitlines())if z[1:4]==y[1:4])
            if step==1:
                [prev]=[p for p in old if all(str(x[u])==p[u]for u in ('i','a','x','y','arm'))]
                assert abs(float(x['J'])-float(prev['J']))<1e-9
            data.append(x)
        print(i,a,step,[(r['arm'],round(r['R'],4),round(r['ms'],2))for r in stats[:8]],flush=True)
    save(W/f'grid{step}-dev{count}.csv',data)
if __name__=='__main__':pilot(*map(int,sys.argv[1:]))
