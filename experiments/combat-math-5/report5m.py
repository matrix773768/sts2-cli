from ctx5 import *
from timed5m import show,PILOT
from oracle5m import test_known
from statistics import median
def load_ref(r):
    n=r['name']
    if r['mask']==12:return read(max((Z5/'bounds').glob(n+'-*.gz'),key=lambda p:read(p)['t']))
    if n=='954464':return read(Z4/'proof/fork-954464.gz')
    if n.startswith(('N','F')):return read(Z5/f'proof/{n}.gz')
    return trial4.proof(r)
def score(q,path):
    k=show(path);unit=q.get('scale',1)
    l,h=F(q['lo'])/unit,F(q['hi'])/unit
    opts=q['options'];c,lo,hi=opts[k]
    x,y=F(lo)/unit,F(hi)/unit
    start=min(F(q[1])/unit for p,q in opts.items()if p.split()[0]==k.split()[0])
    end=min(F(q[2])/unit for p,q in opts.items()if p.split()[0]==k.split()[0])
    assert l<=h and y<5000 and x<=y
    return dict(path=k,now=c,Vlo=str(l),Vhi=str(h),Qlo=str(x),Qhi=str(y),reg_lo=float(max(0,x-h)),reg_hi=float(y-l),
        first_lo=float(max(0,start-h)),first_hi=float(end-l))
def vec(v):return ' '.join(map(str,v))if v else ''
def roots():
    rows=[];costs=[];diag=[];board=[];stats=[]
    for r in read(Z5/'dev.gz')+read(Z5/'new.gz')+read(Z5/'forks.gz'):
        n=r['name'];deck='R'if r['mask']==4 else 'RB'
        q=load_ref(r);assert q['root']==r['public']
        group='transfer'if n.startswith('N')else 'paired_fork'if n.startswith('F')else 'old_fork'if 'at'in r else 'old'
        g,h,b,e,d=r['st']
        board.append(dict(id=n,group=group,deck=deck,hp=r['hp'],g=vec(g),h=vec(h),b=vec(b),e=e,d=d,public=r['public']))
        prefix=dict(id=n,group=group,deck=deck,ref='interval'if deck=='RB'else 'k8',depth=q['t'])
        if 'paths'in r:
            for k,path in zip(['C1','K1'],r['paths']):rows.append(dict(prefix,arm=k,**score(q,path)))
            continue
        stage='screen'if n in PILOT else 'study'
        for st,arms in [(stage,['C1','K1','S1']),('pilot',['C1','K','S'])]:
            if st=='pilot'and n not in PILOT:continue
            base=read(Z5/f'{st}/{n}-C1.gz')
            for k in arms:
                y=read(Z5/f'{st}/{n}-{k}.gz');p=y['p'];assert r['public']==y['root']
                (diag if st=='pilot'else rows).append(dict(prefix,arm=k,**score(q,p['path'])))
                cold,warm=y['cold'],y['warm']
                costs.append(dict(id=n,stage=st,arm=k,trigger=p['trigger'],active=int(p['extra_nodes']>0),path=show(p['path']),estimate=p['v'],
                    cold_ns=cold['ns'],warm_ns=warm['ns'],ratio=cold['ns']/base['cold']['ns'],n=cold['n'],cpu_ns=cold['clock']['cpu']/cold['n'],
                    wall_ns=cold['wall']/cold['n'],engine_cpu_ns=(cold['clock']['after'][2]-cold['clock']['before'][2])/cold['n'],
                    warm_n=warm['n'],warm_cpu_ns=warm['clock']['cpu']/warm['n'],warm_wall_ns=warm['wall']/warm['n'],
                    trigger_ns=p['gate_ns'],nodes=p['nodes'],edges=p['edges'],hits=p['hits'],deals=p['pool'],known=p['extra_nodes'],
                    settles=p['extra_edges'],reveals=p['draw_edges'],cache_hit=p['hit_cache'],cache_miss=p['miss_cache'],fallback=p['fallback']))
    for label,data in [('ROOTS',rows),('PILOT',diag),('COSTS',costs),('STATES',board)]:table(D5/(label+'.csv'),data)
    for stage in ['pilot','study','transfer','active']:
        for k in (['C1','K','S']if stage=='pilot'else ['C1','K1','S1']):
            def select(r):
                if stage=='pilot':return r['stage']=='pilot'
                if r['stage']=='pilot':return False
                if stage=='transfer':return r['id'].startswith('N')
                if stage=='active':return any(s['id']==r['id'] and s['stage']!='pilot'and s['arm']=='K1'and s['active']for s in costs)
                return True
            data=[r for r in costs if r['arm']==k and select(r)]
            ref=[r for r in costs if r['arm']=='C1'and select(r)]
            worst=max(data,key=lambda r:r['cold_ns'])
            v=dict(stage=stage,arm=k,n=len(data),cold_ms=sum(t['cold_ns']for t in data)/1e6,ratio=sum(t['cold_ns']for t in data)/sum(t['cold_ns']for t in ref),
                cpu_ms=sum(t['cpu_ns']for t in data)/1e6,wall_ms=sum(t['wall_ns']for t in data)/1e6,
                median_us=median(t['cold_ns']for t in data)/1e3,warm_us=median(t['warm_ns']for t in data)/1e3,slow=worst['id'],slow_ms=worst['cold_ns']/1e6,
                max_ratio=max(t['ratio']for t in data),fallback=sum(t['fallback']for t in data))
            stats.append(v)
    table(D5/'TIMING.csv',stats)
def windows():
    hands=[];detail=[];frames=[];u=Engine5('joint')
    def emit(label,a,g,h,b,e,d,ans,w=1,den=1):
        m=ans['masks'];v=ans['values'];single=sum(bool(x)for x in g[1:3])==1
        dead='1'if g[1]else'2'
        z=dict(id=label,deck=a,g=vec(g),h=vec(h),b=vec(b),e=e,d=d,w=w,den=den,paths=ans['paths'],instant=v['K'],successor=v['S'])
        for t in '0123':z['loss'+t]=m[t]['K']['K']if t in m else ''
        z['N_minus_K']=z['loss0']-z['loss'+dead]if single and dead in m and '0'in m else ''
        hands.append(z)
        for kind,values in [('policy',ans['opt']),*m.items()]:
            for k,vs in values.items():
                for o in (vs if type(vs)==list else [vs]):
                    detail.append(dict(id=label,set=kind,criterion=k,path=vec(o['path']),draw=o['draw'],mass=o['p'],kill=o['death'],
                        self_paid=o['blood'],guard=o['guard'],energy_left=o['energy'],hit=o['hit'],paid=o['K'],next=vec(o['survivors']),
                        bag=vec(o['left']),tail=o['tail'],combined=o['S']))
    try:
        for file in sorted((Z5/'windows').glob('*.gz')):
            for i,r in enumerate(read(file)):
                key=f'{file.stem}.{i}'
                frames.append(dict(id=key,g=vec(r['g']),b=vec(r['b']),den=r['den'],hands=len(r['hands']),G=r['original'],G0=r['original']-r['rest'],rest=r['rest'],
                    cost=r['k']-r['rest'],K=r['k'],S=r['s']))
                for j,z in enumerate(r['hands']):emit(key+'.'+str(j),r['a'],r['g'],z['h'],z['b'],3,0,z,z['w'],r['den'])
        tape=[]
        for key,r in read(Z5/'native.gz').items():
            for j,x in enumerate(r['log']):
                g,h,b,e,d=x['z']
                tape.append(dict(unit=key,seed=r['inp']['seed'],deck=r['mask'],step=j,hp=x['hp'],g=vec(g),h=vec(h),b=vec(b),e=e,d=d,move=live3.WORDS[x['action']],
                    index=r['tape'][j],paid=x['paid'],support=vec(x['weight']),after=vec(x['next'][0])if x['next']else 'terminal',frame=x['public']))
            if key=='death':continue
            st=r['log'][9]['z']if key=='hit'else r['state']
            st=roots3.state(st)
            emit(key,r['mask'],*st,test_known(u,r['mask'],st))
        for r in read(Z5/'synthetic.gz'):emit('synthetic'+str(r['mask']),r['mask'],*r['st'],r['ans'])
    finally:u.close()
    for k,rows in [('WINDOWS',frames),('HANDS',hands),('OUTCOMES',detail),('NATIVE',tape)]:table(D5/(k+'.csv'),rows)
    print(len(hands),len(detail),len(frames),len(tape))
if __name__=='__main__':roots();windows()
