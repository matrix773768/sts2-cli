"""Public T1 script. Same printed deck, no run relics. Test ticket, alive draws and permanent upgrade."""
from scatplay import *
import rapids
def cases(n):
    extra=[[q['kind'],q['level']]for q in fresh(AREA)['57_7']['frame']['deck'][11:]]
    seeds=disjoint(n,30600)
    for folder in ['control55','bundle-54','cut2','relay-end','duet','wash','lottery']:
        assert set(seeds).isdisjoint(v['seed']for v in get(folder+'/lock.json').get('items',[]))
    return [dict(seed=k,init=True,control=dict(enc='WATERFALL_GIANT_BOSS',add=extra))for k in seeds]
def run(dst='rush-test',n='900',tag='w6'):
    w=rapids.setup();zs=cases(int(n))
    keep(dst+'/lock.json',dict(tag=tag,items=zs,source=pin(HOME/'rushtest.py'),
        rule='If given aggression or blade, play them. Even index play the free gift if available. Resolve choices by lowest action. Finish T1 when power in play.'))
    tally=0;succ=0
    with closing(gates8.Probe('g3'))as pr,observe(tag)as u:
        for i,r in enumerate(zs):
            guard();file=OUT/dst/(str(i)+'.gz')
            if not file.exists():
                f,=pr(**r);g=rapids.gate(f);s=g.init
                steps=[];row=dict(i=i,ticket=0,attack=0,agg=0,returned=0,draw=0,opts=0)
                v=dict(init=f,steps=steps,row=row,ok=False)
                def use(a):
                    nonlocal f,s
                    m=w.compare8(g,s,u,f);idx=m[a]
                    q=dict(a=a,s=s,index=idx);steps.append(q)
                    nf,=pr(actions=[idx]);q['frame']=nf
                    s,fee,b,d=w.edge8(g,s,a,u,s[123],nf)
                    assert s and 0<b<=d
                    q.update(num=b,den=d,paid=fee);f=nf
                try:
                    m=w.compare8(g,s,u,f)
                    if 161 in m:use(161);row['agg']=1
                    if 157 in m:
                        use(157)
                        row['ticket']=s[139]
                        assert steps[-1]['den']==33 and steps[-1]['num']==1
                        if 88 in w.compare8(g,s,u,f)and i%2==0:
                            use(88);row['attack']=1
                            if s[27]:use(min(w.compare8(g,s,u,f)))
                    if row['agg']:
                        assert s[163]==1
                        t=rapids.relation(g,s)
                        row['opts']=sum(((s[0]+s[2])>>(5*j)&31)for j,c in enumerate(t.data)if c[3])
                        use(0)
                        row['returned']=sum(c['level']for c in f['board']['hand']if c['card_type']=='Attack')
                        row['draw']=len(f['board']['hand'])
                        # No upgrades before this turn. No attacks are retained.
                        if not row['attack']:assert row['returned']==int(row['opts']>0)
                    w.compare8(g,s,u,f);v['ok']=True
                except Exception:
                    v['error']=traceback.format_exc()[-820:]
                    if tally<2:print(i,v['error'],flush=True)
                save(file,v)
            if get(file)['ok']:succ+=1
            else:tally+=1
            if (i+1)%200==0:print(i+1,succ,tally,flush=True)
            if u.p.poll()is not None:break
    print('finished',succ,tally)
    assert succ==len(zs)
def report(dst='rush-test',label='RUSH-TEST'):
    w=rapids.setup();rows=[]
    with closing(gates8.Probe('g3'))as pr:
        for i,r in enumerate(get(dst+'/lock.json')['items']):
            v=get(f'{dst}/{i}.gz');assert v['ok']
            a=pr(**r,actions=[t['index']for t in v['steps']])
            assert a==[v['init']]+[t['frame']for t in v['steps']]
            rows.append(dict(v['row'],steps=len(v['steps'])))
    print([sum(r[k]for r in rows)for k in ['steps','agg','returned','attack']],Counter(r['ticket']for r in rows))
    table(label+'.csv',rows)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
