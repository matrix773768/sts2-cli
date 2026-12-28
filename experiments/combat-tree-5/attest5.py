"""Independent local proof reconstruction. Public charge/step on a second binary, never trusts tree selection or its reported coverage."""
from witness5 import *
from series5 import lock
import copy
def verify_lower(rd,s,v):
    # Read the complete tables in stage order. Missing rows are assigned lower 0.
    count=Counter();root=tuple(s);start=0;maximum=0;minimum=INF
    for row in v['R']:
        end=start+row[9]
        m={(b,t,tuple(z)):(a,l,h,w)for b,t,a,l,h,w,*z in v['V'][start:end]}
        assert len(m)==end-start
        key=(*row[-2:],root)
        assert m[key][:3]==(row[4],row[2],row[3])
        @lru_cache(None)
        def lower(k):
            b,t,s=k
            if won(s)or k not in m:return 0
            l=m[k][1];count['states']+=1
            if l==0:return 0
            menu=rd.menu(s);assert menu
            for a in menu:
                c,z=words(rd.p,rd.r,s,'charge',a)
                count['actions']+=1
                if c*Q>=l:continue
                c1,draw,turn,d,law=rd.step(s,a)
                assert z==turn and c1==c and d==sum(law.values())
                value=F(c*Q)
                for u,w in law.items():value+=F(w,d)*lower((b-1,t-z,u))
                assert value>=l
                count['lower_rows']+=len(law)
            return l
        assert lower(key)==row[2]
        maximum=max(maximum,row[2]);minimum=min(minimum,row[3])
        assert row[20:22]==[maximum,minimum]
        start=end;lower.cache_clear()
    assert start==len(v['V']) and v['O'][0][1:3]==[maximum,minimum]
    return count
def compare():
    lock();rows=[];stats=Counter();d=group('dev')
    with ref()as alt,serve()as p:
        for i,r in enumerate(d[:12]):
            a=get(f'pilot/dev/{i}.gz');b=get(f'pilot/base/{i}.gz');rd=Reader(alt,r)
            for u,v in zip(b['records'],a['other'],strict=True):
                s=tuple(u['s']);assert u['legal']==rd.menu(s)
                l=h=None
                for level,(o,c) in enumerate(zip(u['z'],v['R']),1):
                    x,y,m=o['band'];l=x if l==None else max(l,x);h=y if h==None else min(h,y)
                    assert c[1]==level
                    if y!=INF and c[3]!=INF:assert m==c[4] or abs(y/1e9-c[3]/Q)<1e-7
                    assert l/1e9<=c[21]/Q+1e-8 and (h==INF or h/1e9+1e-8>=c[20]/Q)
                    rows.append(dict(i=i,j=u['j'],level=level,old_L=x/1e9,old_U=''if y==INF else y/1e9,old_a=m,old_nodes=o['stats'][0],
                        new_L=c[2]/Q,new_U=''if c[3]==INF else c[3]/Q,new_a=c[4],new_nodes=c[9],old_roundtrip_ms=o['ms'],new_cumulative_ms=c[25]/1e6))
                    stats['stages']+=1;stats['same_n']+=o['stats'][0]==c[9]
                stats['roots']+=1
                stats['retained']+=v['O'][0][2]<INF
                stats['old_finite']+=any(z['band'][1]<INF for z in u['z'])
                stats['exact']+=v['O'][0][1]==v['O'][0][2]
                stats['old_equal']+=max(z['band'][0]for z in u['z'])==min(z['band'][1]for z in u['z'])
        for k in (76,609):
            v=get(f'legacy/{k}.json');r=dict(v,state=v['s']);rd=Reader(alt,r)
            x=band(p,r,v['s'],2,2)
            stats.update(verify_lower(rd,v['s'],x))
            assert x['O']==get(f'pilot/t{k}.gz')['O'] or k==76
            q=get(f'pilot/t{k}.gz');w=rd.inspect(v['s'],q)
            if k==76:assert F(w['value'])>F(12241,6120)>F(x['O'][0][1],Q)
            else:assert F(w['value'])==F(43,6)==F(x['O'][0][1],Q)==F(x['O'][0][2],Q)
            save(f'checks/lower{k}.gz',dict(v=x,info=w))
        for pos,arm,j,levels in [(72,'E',3,2),(478,'Y',3,3),(45,'E',4,2)]:
            y=get(f"prices/{arm}-{pos}-{'None'if arm=='E'else j}.gz")
            r=group('test')[pos//4];s=y['states'][y['idx']];rd=Reader(alt,r)
            x=band(p,r,s,levels,2);c=verify_lower(rd,s,x);stats.update(c)
            v=band(p,r,s,levels,1);w=rd.inspect(s,v)
            assert F(w['value'])<=F(v['O'][0][2],Q)
            if pos==72:
                opts=y['opts'];assert all(u['lo']==u['hi'] for u in opts)
                assert y['summary']['l']=='3' and any(o['lo']=='13' and o['c']==13 for o in opts)
                assert min(F(o['lo'])for o in opts if o['c']>3)>3
            save(f'checks/proof{pos}.gz',dict(full=x,witness=v,count=c,info=w))
    table('PILOT.csv',rows);print(stats);save('checks/pilot.json',stats)
def adversary():
    locks=lock();d=get('demo/reveal.gz')
    report=[]
    def expect(fn,name):
        try:fn()
        except (AssertionError,ValueError,KeyError):report.append(name);return
        raise ValueError('accepted '+name)
    with ref()as alt,serve()as p:
        r=d['r'];rd=Reader(alt,r);s=d['paths'][0]['states'][d['at']]
        proof=d['plans']
        identity=[digest(LIB),digest(V35/'service.exe'),locks['driver'],sha(raw(r['code'])),'unbounded-paid-v1']
        def cold(id,v):
            assert id==identity
            return rd.inspect(s,v)
        assert cold(identity,proof)==d['info']
        expect(lambda:cold(['old',*identity[1:]],proof),'version')
        expect(lambda:cold(identity[:-1]+['net-loss'],proof),'wrong-objective')
        fork=tuple(d['paths'][0]['states'][d['fork']])
        _,_,_,den,law=rd.step(fork,0)
        assert den==252 and len(law)==112
        rare=min(law,key=law.get);assert law[rare]==1
        cut=copy.deepcopy(proof);cut['V']=[v for v in cut['V'] if tuple(v[6:])!=rare]
        assert len(cut['V'])<len(proof['V'])
        expect(lambda:cold(identity,cut),'missing-1-of-252')
        broken=copy.deepcopy(proof);broken['V'].append(broken['V'][-1])
        expect(lambda:cold(identity,broken),'duplicate-state')
        broken=copy.deepcopy(proof);broken['V'][0][2]=255
        expect(lambda:cold(identity,broken),'illegal')
        life=list(s);life[123]=10;life[124]=80
        assert band(p,r,life)['O'][0][1:3]==[0,INF]
        assert band(p,r,s,0)['O'][0][1:3]==[0,INF]
        report.extend(['binding','budget'])
        def action(j,obs,hp=255):
            return old.ask(p,r,'live5',[*old.cfg(),j,*([1,1,3,3]if not j else []),hp,*obs])
        # Inject an out-of-graph observation; resume from it, never from the stored root.
        for j,h in enumerate(d['paths'][0]['states'][:d['at']+1]):a=action(j,h)
        assert a['T'][0][4]==1
        h=d['paths'][0]['states'][-1]
        x=action(j+1,h)
        b=old.roots(old.play(p,r,0,flags=9,state=h))[0]
        assert x['T'][0][4]==3 and x['T'][0][1:4]==[b['path'],b['l'],b['c']]
        assert action(j+2,h)['T'][0][4]==0
        report.append('missing-handle-retired')
        r=group('dev')[4]
        z=get('pilot/base/4.gz')
        for u in old.roots(z['v'])[:6]:
            y=action(u['id'],u['s'],8)
            assert y['T'][0][1:4]==[u['path'],u['l'],u['c']]
        assert y['J'][0][2]==5 and y['J'][0][6]==8
        report.append('hp-equality-refused')
        assert len(set(d['paths'][0]['tape'][d['fork']+1]+d['paths'][1]['tape'][d['fork']+1]))>1
        assert d['paths'][0]['tape'][:d['fork']+1]==d['paths'][1]['tape'][:d['fork']+1]
        report.append('hidden-invariant')
        assert any(q[11]for q in d['v']['R'])
        report.append('repeated-keys')
    save('checks/negative.json',report);print(report)
if __name__=='__main__':
    for a in sys.argv[1:]:globals()[a]()
