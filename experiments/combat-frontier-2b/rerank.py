from depth_pilot import *
S=W/'staged'
VARIANTS=['A21','D21','P32','Q32','L32','N32','D32']
def code_staged():
    f=A/'grid3.rs'
    assert digest(f)==read(OLD/'LOCK-SEA.json')['sha256'][f.relative_to(R.parent).as_posix()]
    src=f.read_text('utf8')
    for old,new in [
        ("b'A'|b'B'|b'C'","b'A'|b'B'|b'C'|b'P'|b'Q'|b'L'|b'N'"),
        ('    decisions:Map<Hand,Choice>,','    decisions:Map<Hand,Choice>,by_depth:Map<(Hand,u8),f64>,'),
        ('let t=if live{self.pick(child)}else{self.choose(child,depth,false)};',
         '''let t=if live&&matches!(self.arm.as_bytes()[0],b'P'|b'Q'|b'L'|b'N'){
                        self.choose(child,depth,true)
                    }else if live{self.pick(child)}else{self.choose(child,depth,false)};'''),
        ('let val=self.choose(s,if self.band.is_some(){1}else{self.detail},true);',
         '''let val=if matches!(self.arm.as_bytes()[0],b'P'|b'Q'|b'L'|b'N'){
            self.staged(s)
        }else{self.choose(s,if self.band.is_some(){1}else{self.detail},true)};''')]:
        src=once(src,old,new)
    return src+'\n'+(X/'rerank.rs').read_text('utf8')
def build_new():
    safe();S.mkdir(exist_ok=True)
    raw=code_staged().encode()
    target=S/'staged.rs'
    if not target.exists():target.write_bytes(raw)
    assert target.read_bytes()==raw
    env=dict(vars(instrument),ready=safe,W=A,S=S)
    exec(once(inspect.getsource(instrument.build),'exe=W/','exe=S/'),env)
    if not (S/'stage.exe').exists():env['build']('stage',target)
def engine():return types.FunctionType(trial.execute.__code__,dict(vars(trial),ready=safe,W=S))
def pilot2():
    hp=verify()['hp'][0];exe=engine();table=[]
    for a in (15,20,3,6):
        if now()>=HAND:return
        v=next(float(F(w['value']))for w in rows(OLD/'SEA-ROOTS.csv')if int(w['a'])==a and w['hp']==hp)
        q=exe('stage','bench',8,a,24,13,6,','.join(VARIANTS),S/f'pilot-{a}-time.csv',hp)
        p=exe('stage','flow',8,a,24,13,0,','.join(VARIANTS),S/f'pilot-{a}-score.csv',hp)
        y=list(csv.reader(q.splitlines()));z=list(csv.reader(p.splitlines()))
        for m in VARIANTS:
            r,info=[t for t in z if t[1]==m]
            assert r[0]=='SCORE'and info[0]=='COUNTS'and not float(r[5])
            if m in ('D21','D32'):
                assert r[4]==next(csv.reader((ROOT/f'grid3-{a}-{m}.csv').read_text().splitlines()))[4]
            ms=mean(int(h[7])for h in y if h[1]==m)/1e6
            table.append(dict(a=a,m=m,V=v,R=float(r[4])-v,ms=ms,comparisons=int(info[4]),deep=int(info[5]),choices=int(info[6])))
            print(a,m,round(float(r[4])-v,4),round(ms,2),*info[4:],flush=True)
    save(DOC/'RERANK-PILOT.csv',table)
if __name__=='__main__':build_new();pilot2()
