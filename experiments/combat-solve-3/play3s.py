from emit3s import *
from machine2 import clock2,cost2,Unit,domain,case,Probe
from drive_ss import verify_physical
def setup(tag):
    add_codes()
    ir=read(Z3s/f'ir/{tag}.json')
    math5.KINDS[118:]=[k for n,k in sorted((v['code'],k)for k,v in ir.items()if v['code']>=118)]
    assert all(math5.KINDS[v['code']]==k for k,v in ir.items())
    return ir
def audit_vars(f,s):
    for c in math5.keys(f['board']):
        if c['kind']=='Claw':
            assert c['damage']==3+c['level']+s[28],(c,s[28])
class U3(Dual):
    def __init__(self,tag):
        self.ir=setup(tag)
        self.p=Engine3s(tag).p;self.width=163;self.legacy=False
    def plan(self,g,s,mode,width=4,picks=3):
        t=time.perf_counter_ns()
        q,mass=super().plan(g,s,mode,width,picks)
        q['ns']=time.perf_counter_ns()-t
        self.p.stdin.write((math5.line(['uses',*g.code,*s])+'\n').encode());self.p.stdin.flush()
        z=self.p.stdout.readline();assert z
        pairs=iter(map(int,z.split()))
        q['uses']={math5.KINDS[i//2]+'+'*(i%2):n for i,n in zip(pairs,pairs,strict=True)}
        return q,mass
def record(lab,u,r,x,mode,game=Extended,width=4,picks=3):
    rec=dict(rank=r['rank'],mode=mode,states=[],quotes=[],tape=[],switch='',width=width,picks=picks)
    lab.load(x,r);inp=x['request'];t=clock2(u,lab)
    try:
        f=check.history(lab(**inp)[0],inp)
        assert f==x['f']
        g=game(f);s=g.init;hp=f['board']['hp']
        rec['code']=g.code
        while s is not None:
            q,mass=u.plan(g,s,mode,width,picks);rec['quotes'].append(q)
            if 'path'not in q:raise ValueError('no terminal plan')
            for ix,a in enumerate(q['path']):
                assert len(rec['tape'])<180
                audit_vars(f,s);acts=check.compare(g,s,u,f);idx=acts[a]
                rec['tape'].append(idx)
                rec['switch']+='F'if mode and int(u.call(g,"route",s,a)[0])else'U'
                nf,=lab(actions=[idx])
                y,c,w,d=check.audit_edge(g,s,a,u,hp,nf)
                rec['states'].append(dict(state=list(map(str,s)),public=sha(raw(f)),idx=idx,action=a,label=g.label(a),weight=w,
                    den=d,price=c,paid=nf['paid'],detail=f['detail'][idx],menu=sorted(acts)))
                if ix+1<len(q['path']):assert y is not None and w==d and a!=0
                s=y;hp-=c;f=nf
            q['real_outside']=int(s is not None and s not in mass)
        rec.update(terminal=sha(raw(f)),dead=int(hp==0),loss=sum(z['price']for z in rec['states']))
        rec.update(cost2(t,clock2(u,lab)))
        full=verify_physical(lab,inp,rec);rec['full']=full
    except Exception:
        rec['error']=traceback.format_exc()[-1100:]
        if 'cpu'not in rec:rec.update(cost2(t,clock2(u,lab)))
    return rec
def show(z):
    print(z['rank'],z['mode'],z.get('loss'),z['switch'],sum(q['edges']for q in z['quotes']),round(z['wall']*1e-6,1),round(z['cpu']*1e-6,1),z.get('error','')[-450:])
def signature_ss(z):
    return [z[k]for k in ('states','full','tape')]+[{k:v for k,v in q.items()if k not in ('fast','guards','ns')}for q in z['quotes']]
