"""Repeated draws. Paid copies have identical options unless the hand or table cap binds."""
import stokeplay as sp
from stokeplay import *
def history(s):
    return [suit()[j-1]for j in s[323:339]if j]+reveal(s)
def rebuilt(w,g,s):
    if s[380]!=195:return saved(w,g,s)
    t=copy.copy(g);t.count=g.count.copy()
    for name in history(s):
        v=w.math5.val(book()['table'][name]);i=v[0]
        if i not in BLOCK:t.count[i]+=1
        if v[:2]not in t.tags:
            t.tags=t.tags+[v[:2]];t.names=t.names+[name];t.data=t.data+[v]
        else:assert v in t.data
    return t
saved=sp.actual
@lru_cache(None)
def ready60():
    w=load();legal0=w.compare8
    sp.actual=rebuilt
    def legal(g,s,u,f):
        if s[380]!=195 or not s[381]:return legal0(g,s,u,f)
        b=f['board'];w.project8(g,s,b);t=rebuilt(w,g,s)
        cs=b['hand']
        block=len(cs)>5 or len(g.data)+len(history(s))+len(cs)-1>16 or any(c['kind']=='HowlFromBeyond'for c in cs)
        loc=[]
        for i,text in enumerate(f['detail']):
            if text.startswith('PlayCard'):
                c=cs[int(re.findall(r'\d+',text)[0])];kind=w.math5.KINDS.index(c['kind'])
                if (block if kind==249 else kind in BLOCK):continue
            loc.append(i)
        v={a:loc[i]for a,i in w.wire6.menu(t,dict(f,detail=[f['detail'][i]for i in loc])).items()}
        mat=u.menu(g,s)
        assert sorted(v)==mat,(sorted(v),mat,history(s),f['detail'])
        return v
    w.compare8=legal
    return w
def admit60(f):
    w=ready60();g=bind(f)
    assert not any(g.x[320:337]) and not g.count[17] and g.enemy!=113
    g.x[377]=195;g.init=(*g.init[:3],*g.x)
    return g
def check(w,u,pr,r,i):
    f,=pr(**r)
    row=dict(i=i,casts=0,names=[],hands=[],commands=0)
    out=dict(init=f,row=row,steps=[],ok=False)
    try:
        g=admit60(f);s=g.init
        def issue(a):
            nonlocal f,s
            code=w.compare8(g,s,u,f)[a]
            step=dict(s=s,a=a,index=code);out['steps'].append(step)
            nf,=pr(actions=[code]);step['frame']=nf
            s,fee,p,d=w.edge8(g,s,a,u,s[123],nf)
            assert 0<p<=d
            step.update(paid=fee,num=p,den=d)
            row['commands']+=1
            f=nf
        for _ in range(3):
            if s is None:break
            m=w.compare8(g,s,u,f)
            if first(g) in m and sum(s[0].to_bytes(16,'little'))>1:
                issue(first(g));row['casts']+=1
                row['names']+=reveal(s);row['hands'].append(list(reveal(s)))
                assert row['names']==history(s)
                w.compare8(g,s,u,f)
            if s is not None:
                issue(0)
                if s:w.compare8(g,s,u,f)
        out['ok']=True
    except Exception as e:out.update(error=exc(e),trace=traceback.format_exc()[-1350:])
    return out
def test(dst='stoveloop',tag='v60',n='128',start='41700'):
    import stokecross
    w=ready60();qs=stokecross.fixtures(int(n),int(start))
    assert {t['seed']for t in qs}.isdisjoint(x['seed']for x in get('stovetest2/lock.json')['items'])
    stats=Counter();errors=Counter()
    keep(dst+'/lock.json',dict(items=qs,tag=tag,code=pin(HOME/'recast.py'),policy='3 turns. First play Stoke if allowed, end.'))
    with closing(gates8.Probe('g3'))as pr,observe(tag)as u:
        for i,r in enumerate(qs):
            if not i%32:guard()
            name=f'{dst}/{i}.gz'
            if (OUT/name).exists():v=get(name)
            else:
                v=check(w,u,pr,r,i);save(name,v)
            if not v['ok']:
                k=v['error'].split()[0];errors[k]+=1
                if errors[k]<=2:print(i,v['row'],v['error'])
            else:stats[v['row']['casts']]+=1
    print(stats,errors)
def run(dst='stove4',tag='v60',keys='21033,7625',arms='Leaf,Tree,Dense'):
    w=ready60();sp.bind=admit60
    sp.run(tag,dst,keys,arms)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
