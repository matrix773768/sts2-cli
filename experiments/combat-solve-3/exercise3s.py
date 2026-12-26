from play3s import *
def trial(lab,u,k,lv,enemy=7):
    name=k+'+'*lv
    for m in domain('diagnostic')[:60]:
        inp=case(m,enemy,[name]);f,=lab(**inp);g=Extended(f);s=g.init
        acts=check.compare(g,s,u,f)
        here=[a for a in acts if g.label(a).split(':')[0]==name]
        if not here:continue
        q,mass=u.plan(g,s,2)
        if k in u.ir:assert q['uses'].get(name),q
        samples=[]
        for a in here:
            if k in u.ir:assert u.call(g,'route',s,a)==['0']
            idx=acts[a];nf,=lab(**inp,actions=[idx])[1:]
            y,c,w,d=check.audit_edge(g,s,a,u,f['board']['hp'],nf)
            if y is not None:
                audit_vars(nf,y);check.compare(g,y,u,nf)
            fee,n,t,den,fan=u.step(g,s,a)
            assert sum(z for z,_ in fan)==den
            if g.data[(a-1)//4][2]:
                empty=list(s);empty[21]=0
                assert a not in u.menu(g,empty)
            samples.append([a,idx,w,d,len(fan),sha(raw(nf))])
        return dict(name=name,inp=inp,samples=samples,uses=q['uses'],plan=q.get('path'))
    raise ValueError(name)
def exercise(tag,keys,stage):
    lab=Probe('g3');u=U3(tag);out={}
    try:
        for k in keys:
            for lv in (0,1):
                name=k+'+'*lv
                try:
                    row=trial(lab,u,k,lv)
                    print(name,[r[:5]for r in row['samples']]);out[name]=row
                except Exception:
                    out[name]=dict(error=traceback.format_exc()[-1600:])
                    print(out[name]['error'][:1150])
        put3s('tests/'+stage+'.gz',out)
    finally:u.close();lab.close()
    assert not any('error'in r for r in out.values())
if __name__=='__main__':exercise(sys.argv[1],sys.argv[3:]or LEARN,sys.argv[2])
