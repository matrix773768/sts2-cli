"""Repeat physical play on the unrepresented Seapunk combinations and seven paired controls."""
from sea import *
import types,inspect
Q=Z/'play'
def path(mode,z,a):return Q/f'{mode}-{z:02}-{a:02}.gz'
def cases(xs,z,a):
    return [(s,s*2048+a*32+19)for s in xs[z*span:(z+1)*span]]
def give(mode,lane,total):
    pl=validate()
    Q.mkdir(exist_ok=True)
    for k,(z,a)in enumerate(schedule()):
        if k%total!=lane:continue
        p=path(mode,z,a)
        if p.with_suffix('.ok').exists():
            assert read(p.with_suffix('.ok'))['sha']==digest(p)
            continue
        if now()>'2026-12-30T23:50:00':return
        ready()
        print(mode,z,a,now(),flush=True)
        yield p,8,a,cases(pl['seeds'],z,a)
def t(lane,total):
    import fresh
    # Isolated T host, consume only this new schedule.
    assert total==4 and all(tag('T',z,i,a).with_suffix('.ok').exists()for j,(z,i,a)in enumerate(order()) if j%4==lane)
    play=types.FunctionType(fresh.run_t.__code__,dict(vars(fresh),assign=give))
    play(lane,total)
def joint(i,a,arms):
    import duolive
    from functools import lru_cache
    class Joint:
        def __init__(self):
            self.f=duolive.Script(i,a,['D21','M21'])
            self.u=subprocess.Popen([W/'grid3.exe','ask','8',str(a),'1.1','0','13','0','A21'],stdin=-1,stdout=-1)
            self.costs=lru_cache(None)(self.fetch)
        def fetch(self,h):
            self.u.stdin.write((' '.join(map(str,h))+'\n').encode());self.u.stdin.flush()
            p,c,v=self.u.stdout.readline().split()
            return dict(self.f.costs(h),A21=(duolive.op.word(p.decode()),int(c),float(v)))
        def close(self):
            self.f.close();self.u.stdin.close();assert self.u.wait()==0
            self.costs.cache_clear()
    return Joint()
def play(mode,lane,total):
    # Same tape recorder. Both mathematical implementations get the same
    # compact public state. P runs separately without loading either planner.
    import newplays
    src=inspect.getsource(newplays.run)
    src=src.replace("['D21','M21']","['D21','M21','A21']")
    env=dict(vars(newplays),Script=joint,assign=give)
    exec(src,env)
    env['run'](mode,lane,total)
def verify(follow=False):
    import duolive as duo
    from contextlib import closing
    pl=validate()
    q=pl['seeds']
    todo=schedule()
    with closing(duo.op.Lab())as lab:
        while todo:
            missing=[]
            for z,a in todo:
                p=path('pass',z,a);m=p.with_suffix('.ok')
                files=[path(h,z,a)for h in 'PTD']
                if m.is_file():
                    assert read(m)['sha']==digest(p)and read(m)['sources']==[digest(f)for f in files]
                    continue
                if not all(f.with_suffix('.ok').is_file()for f in files):
                    missing.append((z,a));continue
                ready()
                records=[];witness={};same=0
                compare=joint(8,a,[]) if not z else None
                try:
                    for (s,n),(l,n1,b),(r,n2,h),(v,n3,d)in zip(cases(q,z,a),*map(unpack,files),strict=True):
                        assert n==n1==n2==n3==duo.op.seed(s,19,a)and s==l==r==v
                        assert h['arm']=='S' and not ('error'in h or 'pass_to_native'in h) and set(d)=={'D21','M21','A21'}
                        rec=dict(i=8,a=a,z=z,master=s,n=n,t_ns=h['e58_ns']+h['gate_ns'],p_sec=b['P']['cost']['wall'])
                        entered=None
                        for arm,who in {'T':h,**d,**b}.items():
                            tape=who['tape'];frames=lab(seed=n,init=True,actions=tape)
                            if entered is None:entered=frames[0]
                            assert frames[0]==entered
                            counter=collections.Counter()
                            g,pay,events=duo.op.replay(n,frames,counter)
                            assert counter['win']+counter['death']==1
                            win=counter['win'];life=frames[-1]['settled'] if win else 0
                            code=duo.op.rid(g)
                            assert life==(70-pay)*win and rec.setdefault('root',code)==code
                            if not win:assert pay==64
                            for name,x in zip(('hp','win','steps','segments','loss'),[life,win,len(tape),len(events),pay]):
                                rec[arm+'_'+name]=x
                            if arm=='T':
                                assert win==int(not h['death']) and life==h['settled']and pay==sum(h['paid'])
                                for info,(_,st,word,cost)in zip(h['quotes'],events,strict=True):
                                    opts=duo.menu4(a,info)
                                    assert opts[info['j']]==duo.decode4(a,info['path'])==word and info['fee']==cost
                                    k=(info['state'],duo.vector(info['turn']-1,st))
                                    x=(info['quote'],info['j'],tuple(opts))
                                    same+=k in witness
                                    assert witness.setdefault(k,x)==x
                            else:
                                assert (who['hp'],who['won'],who['root'],who['loss'])==(life,win,code,pay)
                                for k,item in (('history',events),('start',frames[0]),('end',frames[-1])):
                                    assert who[k]==duo.op.sha(duo.op.raw(item))
                                if compare and arm!='P':
                                    index=0
                                    for _,st,word,cost in events:
                                        assert compare.costs(duo.vector(index,st))[arm][:2]==(word,cost)
                                        index+=int(word[-1]=='E')
                        records.append([s,n,rec])
                finally:
                    if compare:compare.close()
                assert len(records)==span
                with gzip.open(p,'xb',compresslevel=3)as f:f.write(orjson.dumps(records))
                dump(m,dict(n=span,sha=digest(p),sources=[digest(f)for f in files],matches=same,utc=now()))
                print(z,a,same,flush=True)
            todo=missing
            if not follow or now()>'2026-12-30T23:55:00' or not todo:return
            ready(False);time.sleep(120)
def results(end):
    import worlds
    assert end==6 or end in (1,2,4)and now()>'2026-12-30T23:50:00'
    def current(i,a,pl,end):
        u=[]
        for z in range(end):
            p=path('pass',z,a)
            assert [digest(path(v,z,a))for v in 'PTD']==read(p.with_suffix('.ok'))['sources']
            for (s,n),r in zip(cases(pl['seeds'],z,a),unpack(p),strict=True):
                assert [s,n]==r[:2]
                u.append(r[2])
        return u
    code=inspect.getsource(worlds.combine)
    # Single common master resample across all decks. Do not mix in the 35-cell test.
    changes=[('for i in (7,8):','for i in (8,):'),('if not historical and end!=nb:', 'if False:'),
        ('assert not set(clusters[7])&set(clusters[8])','assert len(clusters[8])==span*end'),
        ("'OP4-LIVE'if historical else 'A1'","'SEA-LIVE'"),('581734','582819'),('617461','698375')]
    for x,y in changes:
        assert x in code;code=code.replace(x,y)
    lo=code.index('for grp,sub in ');hi=code.index('            if historical and grp',lo)
    code=code[:lo]+"""for grp,sub in [('all',todo),('new21',hold),('old7',grid4),('withR',[k for k in hold if 3 in op.COMB[k[1]]]),('noR',[k for k in hold if 3 not in op.COMB[k[1]]])]:
"""+code[hi:]
    env=dict(vars(worlds),load=validate,recent=current,allpairs=[(8,a)for a in range(28)],hold=[(8,a)for a in extra],grid4=[(8,a)for a in published],methods=('P','T','D21','M21','A21'),comparisons=worlds.comparisons+[('A21','D21'),('A21','T')])
    exec(code,env)
    env['combine'](False,end)
if __name__=='__main__':
    arm=sys.argv[1]
    if arm=='T':t(int(sys.argv[2]),4)
    elif arm in ('D','P'):play(arm,0,1)
    elif arm=='report':results(int(sys.argv[2])if len(sys.argv)>2 else 6)
    else:verify('follow'in sys.argv)
