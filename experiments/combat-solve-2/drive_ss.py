from survey_ss import *
from machine2 import clock2,cost2,Bound,Unit
from battles import play2,Solver,verify_physical
COUNTS='nodes edges fast hits barriers rows drawn truncated discarded depth turns closed open peaks guards'.split()
PILOTSS='13969 4138 25489 20378 11681 12690'.split()
def panel_rows():
    auth();return read(Zss/'survey.gz')
def actual(rows):
    data={x['r']['entry_key']:x for _,_,x in openings(rows)}
    for r in rows:
        x=data[r['entry']];allow(x['r'],r['part'])
        assert (sha(raw(x['f'])),sha(raw(x['request'])),x['r']['world_key'])==(r['public'],r['request'],r['donor'])
    return data
class Host(Bound):
    def __init__(self):super().__init__(lambda r:allow(r,self.part))
    def load(self,x,r):
        self.part=r['part'];self.bind(x);self.guard(x['r'])
    def __call__(self,**kw):
        self.guard(self.row)
        return super().__call__(**kw)
class Dual(math5.Machine):
    def __init__(self,tag):
        self.p=Enginess(tag).p
        self.width=163;self.legacy=False
    def plan(self,g,s,mode,width=4,picks=3):
        data=self.call(g,'plan',s,mode,width,picks)
        q=dict(zip(COUNTS,map(int,data[:15]),strict=True))
        if data[15]=='open':return q,[]
        word=int(data[15]);tail=list(map(int,data[20:]))
        assert len(tail)%163==0
        mass=[tuple(tail[j:j+163])for j in range(0,len(tail),163)]
        return dict(q,path=[word>>(8*i)&255 for i in range(int(data[16]))],
            value=data[17],unseen=int(data[18]),den=int(data[19])),mass
def lane(g,s,a):
    multi=g.enemy in (105,106,107)
    extra=(28,29,30,44,57,58,59,60,61,63)if multi else ()
    if a%4==0:return 0
    if g.enemy==105 and 1<=a<=64 and g.data[(a-1)//4][3] and (s[15]+2*((a-1)%4))%3==1:return 0
    return int(not g.razor and (multi or g.enemy in (0,4,7,18,19,100,101,102,103,104,108,112,124,125))
        and 1<=a<=64 and g.data[(a-1)//4][0] in (0,1,2,4,5,11,12,13)
        and not any(x for j,x in enumerate(s[3:])if j>=20 and j not in (20,22,23,26,31,32,42,43,*extra)))
def record(lab,u,r,x,mode,game=Game,width=4,picks=3):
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
                acts=check.compare(g,s,u,f);idx=acts[a]
                rec['tape'].append(idx)
                rec['switch']+='F'if mode and lane(g,s,a)else'U'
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
    return [z[k]for k in ('states','full','tape')]+[{k:v for k,v in q.items()if k not in ('fast','guards')}for q in z['quotes']]
def pilots():
    sub={r['rank']:r for r in panel_rows()}
    rows=[sub[k]for k in PILOTSS]
    assert len({r['donor']for r in rows})==6 and all(r['part']=='build'and r['wide']for r in rows)
    putss('pilot.json',rows)
    data=actual(rows);lab=Host();u=Dual('start')
    try:
        for r in rows:
            path=f"pilot/{r['rank']}.gz"
            if (Zss/path).exists():continue
            v=[]
            for mode in (0,1,2):
                z=record(lab,u,r,data[r['entry']],mode);v.append(z);show(z)
                if 'error'in z:break
            putss(path,v)
            if len(v)==3 and all('error'not in z for z in v):
                assert signature_ss(v[0])==signature_ss(v[1])==signature_ss(v[2])
    finally:lab.close();u.close()
if __name__=='__main__':pilots()
