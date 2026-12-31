"""Complete payment histograms independent of the policy and matched closed-loop checks."""
from staged_test import *
DIR=W/'cash'
RAW=DIR/'raw'
EARLY=['N32','F32','J32','T32']
def source_for(exe):
    if exe=='recast':
        src=code_staged()
        assert src.encode()==(S/'staged.rs').read_bytes()
        ids="b'P'|b'Q'|b'L'|b'N'"
        assert src.count(ids)==3
        src=src.replace(ids,ids+"|b'T'|b'F'|b'J'")
        src=once(src,'    decisions:Map<Hand,Choice>,','    delayed:Map<Fight,f64>,decisions:Map<Hand,Choice>,')
        src=once(src,"b'Q'=>0.50,","b'Q'|b'T'|b'F'|b'J'=>0.50,")
        src=once(src,'        let left=self.value_at(s,x.y,3);',"""        if matches!(mode,b'T'|b'F'|b'J')&& !x.y.left(s.g.hp).contains(&0)&& !y.y.left(s.g.hp).contains(&0){
            let left=self.priced_step(s,x,mode);
            let right=self.priced_step(s,y,mode);
            return if better(&right,&left,s){right}else{left}
        }
        let left=self.value_at(s,x.y,3);""")
        src+='\n'+(X/'patches.rs').read_text('utf8')
        call='pick'
    else:
        assert exe=='till'
        src=text()
        assert (Z/'policy.rs').read_bytes()==src.encode()
        call='online'
    src=once(src,'        "flow"=>for m in methods{','''        "cash"=>for m in methods{
            let mut actor=PairActor::new(i,a,end,m);
            for &hp in &hps{tally(&mut actor,hp,d)}
        },
        "flow"=>for m in methods{''')
    return src+'\n'+(X/'tally.rs').read_text('utf8').replace('policy_for_tally',call)
def build_cash():
    check_stage();DIR.mkdir(exist_ok=True)
    env=dict(vars(instrument),ready=safe,W=A,DIR=DIR)
    exec(once(inspect.getsource(instrument.build),'exe=W/','exe=DIR/'),env)
    for exe in ('till','recast'):
        f=DIR/(exe+'.rs');raw=source_for(exe).encode()
        if not f.exists():f.write_bytes(raw)
        assert f.read_bytes()==raw
        if not (DIR/(exe+'.exe')).exists():env['build'](exe,f)
def cash_engine():return types.FunctionType(trial.execute.__code__,dict(vars(trial),ready=safe,W=DIR))
def parse_record(row):
    tag,m,x,y,n,score,xp,turns,*p=row
    assert tag=='CASH'and len(p)==65
    v=list(map(float,p))
    assert min(v)>=0 and abs(sum(v)-1)<1e-9
    paid=sum(i*u for i,u in enumerate(v))
    hp=sum((70-i)*u for i,u in enumerate(v[:64]))
    assert abs(hp-(70-paid-6*v[64]))<1e-8 and float(score)>=paid-1.e-8
    return dict(m=m,hp=x+'.'+y,n=int(n),J=float(score),segments=float(xp),turns=float(turns),death=v[-1],
                low=sum(v[54:]),close=sum(v[59:]),loss=paid,settled=hp,overrun=float(score)-paid)
def pilot():
    hp=check_stage()['hp'][0];play=cash_engine()
    ref={(int(r['a']),r['hp']):float(F(r['value']))for r in rows(OLD/'SEA-ROOTS.csv')}
    table=[]
    for a in PILOT:
        safe()
        for exe,arms,base in [('recast',EARLY,'STAGED'),('till',['D21',H],'REPLAN')]:
            d=play(exe,'cash',8,a,24,13,0,','.join(arms),DIR/f'test-{a}-{exe}.csv',hp)
            p=play(exe,'bench',8,a,24,13,8,','.join(arms),DIR/f'cold-{a}-{exe}.csv',hp)
            v=list(csv.reader(p.splitlines()))
            for row in csv.reader(d.splitlines()):
                r=parse_record(row);m=r['m']
                if m==arms[0]or exe=='till':
                    prior=next(u for u in rows(DOC/f'{base}-ROOT.csv')if int(u['a'])==a and u['hp']==hp and u['method']==m)
                    assert abs(float(prior['J'])-r['J'])<1e-8 and r['n']==int(prior['states'])
                r.update(a=a,R=r['J']-ref[a,hp],ms=mean(int(x[7])for x in v if x[1]==m)/1.e6)
                table.append(r)
                print(a,m,*(round(r[f],5)for f in ['R','death','ms']),flush=True)
    save(DOC/'TALLY-PILOT.csv',table)
if __name__=='__main__':
    if sys.argv[1]=='build':build_cash()
    if sys.argv[1]=='pilot':pilot()
