"""Separate mechanism branch. G6 scoring, lookahead, work and aggregation are frozen."""
from trial import *
import compile5,inspect
TAGS={0:'D0',4:'R',3:'Dismantle',19:'Dismantle+R',6:'Bloodletting',24:'R+Bloodletting'}
XFER='xfer1'
def ctl(i,a):
    return dict(enc=IDS[i],add=[[['Bludgeon','IronWave','Dismantle','ShrugItOff','Inflame','Bloodletting'][k],0]for k in COMB[a]])
def make():
    src=(J/'build/v02/main.rs').read_text('utf8')
    assert src==compile5.source5()
    # Index 6 is an attack with a possible second hit. Index 9 is a zero-cost
    # skill that trades HP for energy. Neither is removed. Masks are exclusive.
    changes=[
      ('6=>(1,9,0,0)','6=>(1,8,0,0)'),('9=>(2,0,30,0)','9=>(0,0,0,0)'),
      ('if e==0{return}','if n.iter().sum::<u8>()>=5{return}'),
      ('else if k==9{g.f%3}',''),
      ('if k==9{z.f+=1}','if k==9{pay+=3}'),
      ('z.q[j]=g.q[j].saturating_sub(damage);','let damage=if k==6 && g.v[j]>0{damage*2}else{damage};z.q[j]=g.q[j].saturating_sub(damage);'),
      ('else if k==6||k==7','else if k==7'),
      ('generate(a,z,e-en,block,pay,w,need,r)','generate(a,z,e-en+if k==9{2}else{0},block,pay,w,need,r)'),
      ('o.need[8]==0{continue}','o.need[8]==0 && o.need[9]==0{continue}')
    ]
    for u,v in changes:
        assert src.count(u)==1,u
        src=src.replace(u,v)
    # Max hand 5 in this subdomain. Playing R loses one then draws one.
    # Revealing before paying for energy is not generally feasible.
    return src
class Transition:
    """Generate Python primitive rules from parent definitions, isolated namespace."""
    def __init__(self):
        import rules4,native4,delta,live5
        ns=dict(vars(rules4));ns.update(vars(native4));ns.update(vars(delta));ns.update(vars(live5))
        ns.update(CARDS=['Bludgeon','IronWave','Dismantle','ShrugItOff','Inflame','Bloodletting'],
            CARDDATA=CARDDATA[:6]+((1,8,0,0),CARDDATA[7],CARDDATA[8],(0,0,0,0)))
        for fun in [native4.kind,native4.counts,rules4.card,rules4.encode,rules4.legal,rules4.step,rules4.boundary,
                delta.origin,delta.snap,delta.see,delta.check,delta.replay,live5.opening,live5.follow,live5.fight]:
            code=inspect.getsource(fun)
            if fun==rules4.step:
                code=code.replace('if vul and i','if j==6 and g[3+t]:hit*=2\n        if vul and i').replace('if j==9:v[10]+=1','if j==9:return tuple(v),h,e+2,d,3')
            if fun in [rules4.boundary,delta.replay]:
                code=code.replace("k[0]in 'PR'","k[0]=='R'")
            if fun==delta.replay:
                code=code.replace('    assert total==','''    if path:
        assert hp<=0 and path[-1]=="V"
        history.append((s,start,tuple(path),3*path.count("V")))
    assert total==''')
            if fun==live5.fight:
                code=code.replace('frames.append(f)','frames.append(f)\n            if "board" not in f:break')
            exec(code,ns)
        self.ns=ns
    def replay(self,n,x):
        c=Counter();g,l,h=self.ns['replay'](n,x,c)
        return c,g,l,h
class TransferProbe(Probe):
    def __init__(self):
        super().__init__()
        self.active=None
    def __call__(self,**kw):
        if 'seed'in kw:kw['control']=self.active
        xs=super().__call__(**kw)
        for y in xs:
            if 'menu'in y:y['menu']=[s.replace('Bloodletting','V').replace('Dismantle','P')for s in y['menu']]
        return xs
def settings(i,a):
    frozen=read(J/'search-freeze.json')
    return frozen['policies'][cell(i,4 if a in (4,19,24)else 0)]
def plan():
    old=reserved()
    for dm,n in [('development',5450),('challenge',1)]:
        for s in itertools.islice(masters(dm),n):old.update((s,identity(s)['low32']))
    for dm in ('confirmation','validation'):
        for q in read(J/f'registry/{dm}.gz')['clusters']:old.update([q['master'],q['private']['low32']])
    ss=masters('challenge');lab=Lab();lst=[]
    for i in ORDER:
        counts={p:24//len(spec.HP[i])for p in spec.HP[i]}
        for s in ss:
            u=identity(s)['low32']
            if s in old or u in old or u==s:continue
            old.update((u,s))
            f=lab.start(seed(s,i,0));hp=origin(i,0,f)[1:3]
            if not counts[hp]:continue
            counts[hp]-=1;lst.append([i,s,hp])
            if not any(counts.values()):break
    lab.close()
    assert len(lst)==92
    c=dict(t=now(),cases=lst,cards=TAGS,v=hashfile(J/'build'/XFER/'roll.exe'),code=hashfile(HOME/'transfer5.py'),
        freeze=hashfile(J/'search-freeze.json'),registry=hashfile(J/'registry/confirmation.gz'),adapter='Dismantle=6/P Bloodletting=9/V. R maps to R search settings; all other decks to D0. No heuristic or budget change.')
    print(store('transfer/lock.json',c),now())
def select(lab,slot,i,a):
    lab.active=ctl(i,a);slot.write_bytes(raw(lab.active))
def row(lab,pl,adapter,i,a,s,hp,k):
    n=seed(s,i,a);cfg=settings(i,a)
    before=clock5(lab,pl)
    if k=='X':
        frames,tape,r=adapter.ns['fight'](lab,pl,n,i,a,cfg)
        after=clock5(lab,pl);env=0
        x=dict(parts=r['parts'],fallback=r['fallback'],first=r['first'],work=r['work'])
    else:
        w,t=host.play(n,k)
        after=clock5(lab,pl)
        baseline(k,w)
        first,env,_=w['opt5']
        tape=w['tape'];frames=lab(seed=n,init=True,actions=tape)
        assert frames[0]['board']==w['audit_root_public']['board']
        x=dict(first=first)
    cpu=after[1]-before[1]+after[2]-before[2]-env
    cnt,g,l,h=adapter.replay(n,frames)
    assert list(g[1:3])==hp
    if k=='X'and not r['fallback']:
        assert len(h)==len(x['parts'])
        for (off,st,seq,paid),p in zip(h,x['parts']):
            assert st==p['root']and tuple(p['path'][:len(seq)])==seq
    return dict(n=n,s=s,i=i,a=a,arm=k,tape=tape,digest=sha(raw(frames)),init=sha(raw(frames[0])),history=sha(raw(h)),cpu=cpu,wall=after[0]-before[0],before=before,after=after,env=env,c=cnt,loss=l,peak=meter(pl.p)[1],**x)
def batch(n,j):
    c=read(J/'transfer/lock.json')
    assert c['code']==hashfile(HOME/'transfer5.py') and c['v']==hashfile(J/'build'/XFER/'roll.exe')
    slot=J/f'hosts/transfer-{time.time_ns()}-cell.json'
    slot.write_bytes(b'null')
    os.environ['OPT5_CELL']=str(slot)
    parent,pl,info=started('xfer',XFER,j);parent.close()
    adapter=Transition();lab=TransferProbe()
    for ix,(i,s,hp)in enumerate(c['cases']):
        if ix%n!=j:continue
        for b,a in enumerate(TAGS):
            p=J/f'transfer/rows/{s}-{a}.gz'
            if p.exists():continue
            safe(10e9)
            assert left()>2300
            select(lab,slot,i,a)
            order=list(itertools.permutations('PWX'))[(b+ix)%6]
            rows={k:row(lab,pl,adapter,i,a,s,hp,k)for k in order}
            assert len(set(z['init']for z in rows.values()))==1
            store(p,rows)
        if (ix//n)%4==0:print(j,ix,now(),flush=True)
    lab.close();pl.close()
def check():
    lab=TransferProbe();ad=Transition();out=[];total=Counter()
    for i,s,hp in read(J/'transfer/lock.json')['cases']:
        for a in TAGS:
            lab.active=ctl(i,a)
            for k,x in read(J/f'transfer/rows/{s}-{a}.gz').items():
                v=lab(seed=x['n'],init=True,actions=x['tape'])
                assert sha(raw(v))==x['digest']
                c,g,l,h=ad.replay(x['n'],v);assert dict(c)==x['c'] and l==x['loss'] and sha(raw(h))==x['history']
                total.update(c)
                out.append(dict(i=i,a=a,master=s,arm=k,loss=l,death=c['death'],steps=c['step'],cost=x['cpu'],wall=x['wall'],first=x['first'],peak=x['peak'],work=x.get('work',0),fallback=int(x.get('fallback',0)),actionV=c['V'],actionP=c['P'],draw=c['R'],max_pre=max([q['states']for p in x.get('parts',[])for q in p['tries']]or [0])))
    lab.close();sheet('TRANSFER',out);print(total,now())
    store('transfer/checked.json',dict(events=total,files=source(J/'transfer/rows')))
if __name__=='__main__':
    cmd=sys.argv[1]
    if cmd=='build':src=make();compile5.source5=lambda:src;compile5.build(XFER)
    elif cmd=='plan':plan()
    elif cmd=='part':batch(*map(int,sys.argv[2:]))
    elif cmd=='run':
        n=int(sys.argv[2]);assert n<=3
        ps=[subprocess.Popen([sys.executable,'-B',__file__,'part',str(n),str(j)])for j in range(n)]
        assert not any([p.wait()for p in ps])
    elif cmd=='check':check()
