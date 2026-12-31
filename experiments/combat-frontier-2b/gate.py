"""Instrument N32 on A21's public decision tape. Force only the last pair as an offline diagnostic."""
from staged_test import *
from swap import loadq,result
from prices import word4
GATE=W/'gate'
def gatesrc():
    src=code_staged()
    m=src.index('    fn staged(')
    run=src[m:]
    run=once(run,'if y.left(s.g.hp)==[0,0]{return c}', '''if y.left(s.g.hp)==[0,0]{
                if self.arm=="N32"{print!("0 ")}
                return c
            }''')
    run=once(run,'        let mode=self.arm.as_bytes()[0];','''        let mode=self.arm.as_bytes()[0];
        let note=mode==b'N';
        if note{
            print!("{} ",shortlist.len());
            for (c,_)in &shortlist{print!("{} {:.12} ",c.y.end_word(s),c.quote)}
        }''')
    run=once(run,'        if selected.len()==1{return best}', '''        if note{print!("{} ",selected.len())}
        if selected.len()==1{return best}''')
    run=once(run,'        if y.quote-x.quote>limit||limit==0.{return x}', '''        if note{
            for (c,_)in &selected{print!("{} {:.12} ",c.y.end_word(s),c.quote)}
            let left=self.value_at(s,x.y,3);let right=self.value_at(s,y.y,3);
            let wanted=if better(&right,&left,s){right}else{left};
            print!("{} {} {} {} ",(limit>0.)as u8,(limit>0.&&y.quote-x.quote<=limit)as u8,
                wanted.y.end_word(s),x.y.left(s.g.hp).iter().zip(y.y.left(s.g.hp)).filter(|(a,b)|**a==0&&*b==0).count());
        }
        if y.quote-x.quote>limit||limit==0.{return x}''')
    return src[:m]+run
def build():
    check_stage()
    GATE.mkdir(exist_ok=True);f=GATE/'detail.rs'
    raw=gatesrc().encode()
    if not f.exists():f.write_bytes(raw)
    assert f.read_bytes()==raw
    env=dict(vars(instrument),ready=safe,W=A,GATE=GATE)
    exec(once(inspect.getsource(instrument.build),'exe=W/','exe=GATE/'),env)
    if not(GATE/'detail.exe').exists():env['build']('detail',f)
    stamp('LOCK-GATE',dict(cells=BATCH,rule='TRANSPORT.md',anchor='A21 real living visits',time='forced deep only for diagnostic reprice'),
        [DOC/'TRANSPORT.md',GATE/'detail.exe',f,DOC/'LOCK-STAGED.json'])
def gate(a):
    safe()
    assert read(DOC/'LOCK-GATE.json')['hashes'][(GATE/'detail.exe').relative_to(R.parent).as_posix()]==digest(GATE/'detail.exe')
    target=GATE/f'visits-{a}.gz'
    if target.with_suffix('.ok').exists():assert read(target.with_suffix('.ok'))['sha']==digest(target);return
    h,table=loadq(a);needed={}
    for s,m,idx,z,off,j,u,p,death,options,f in h['events']:
        if m=='A21':
            e=needed.setdefault(j,(u,[]))
            assert e[0]==u
            e[1].append(s)
    high=0;t=time.perf_counter();work=[]
    def actor():
        return subprocess.Popen([GATE/'detail.exe','ask','8',str(a),'1.1','0','13','0','N32,P32,A21'],stdin=-1,stdout=-1)
    p=actor()
    try:
        for j,(base,seeds)in needed.items():
            if len(work)%50==0:
                safe(False)
                if now()>=HAND:return
            z,st,horizon,V,best,menu=table[j]
            p.stdin.write((' '.join(map(str,vector(z,st)))+'\n').encode());p.stdin.flush()
            vals=p.stdout.readline().split();it=iter(vals)
            count=int(next(it));alive=trigger=both=0;bucket='lethal'
            raw={int(next(it)):float(next(it))for _ in range(count)}
            keep=int(next(it))if raw else 0
            mid={int(next(it)):float(next(it))for _ in range(keep)}if keep>1 else {}
            if mid:alive,trigger,forced,both=[int(next(it))for _ in range(4)]
            picks=[(int(next(it)),int(next(it)),float(next(it)))for _ in range(3)]
            assert not list(it)and picks[-1][0]==base and all(menu[w][0]==fee for w,fee,_ in picks)
            n,q=[x[0]for x in picks[:2]]
            coarse=next(iter(raw))if raw else n
            if not mid:forced=coarse
            assert (not mid and q==coarse)or q==next(iter(mid))
            assert n==(forced if trigger else q)
            gap=(list(mid.values())[1]-mid[q])if mid else 0
            if count:
                if keep==1:bucket='alone'
                elif trigger:bucket='single'if all(st[0][1:3])==False else 'can_kill'
                elif gap>.5:bucket='margin'
                else:bucket='double'
            def value(w):return float(menu[w][1]-V)
            first=list(raw.values())
            candidates=list(raw)or[n]
            inband=[k for k in raw if raw[k]<=raw[coarse]+2.500000001]or[n]
            retained=list(mid)or[n]
            reserve=min(map(value,candidates))
            band=min(map(value,inband))
            room=min(map(value,retained))
            top2=min(map(value,retained[:2]))
            # Zero-cost equivalences at a tied threshold can differ by roundoff in the printout.
            assert -1e-8<=reserve<=band+1e-8 and band<=room+1e-8 and room<=top2+1e-8 and top2<=value(n)+1e-8
            kinds=lambda u:op.word(u)[-1][0]
            work.append(dict(j=j,seeds=seeds,z=z+1,st=st,key=bucket,alive=alive,trigger=trigger,same=both,
                raw=count,band=len(inband),kept=keep,close=gap,cgap=first[1]-first[0]if count>1 else 0.,
                A=base,P=q,N=n,F=forced,C=coarse,ideal=best,score=[value(u)for u in (base,q,n,forced,coarse)],
                bound=[reserve,band,room,top2],draw=any(kinds(u)in 'RP'for u in (base,q,n)),phase=int(all(st[0][1:3])),
                active=int(st[3]<3),type=kinds(n)))
            high=max(high,peak(p));assert high<5.5e9
            if high>4e9 and peak(p)>4e9:
                p.stdin.close();assert p.wait()==0;p=actor()
            if len(work)%800==1:print('gate',a,len(work),round(time.perf_counter()-t,1),high,flush=True)
    finally:
        p.stdin.close();assert p.wait()==0
    pack(target,work,t)
    print('end',a,len(work),round(time.perf_counter()-t,1),high,flush=True)
if __name__=='__main__':
    if sys.argv[1]=='build':build()
    if sys.argv[1]=='run':
        for a in BATCH[int(sys.argv[2])::int(sys.argv[3])]:
            if now()<HAND:gate(a)
