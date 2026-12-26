from wire6 import *
def playcard(f,k):
    return [i for i,t in enumerate(f['detail']) if t.startswith('PlayCard')and f['board']['hand'][int(re.findall(r'\d+',t)[0])]['kind']==k]
def trace(p,u,v,delayed=False):
    inp=v['inp'];tape=[];frames=[];s=None
    def act(i):
        nonlocal s,f,hp
        choices=compare(g,s,u,f);a,=[a for a,j in choices.items()if i==j]
        tape.append(i)
        nf,=p(actions=[i])
        expected=s
        s,c,w,d=edge(g,s,a,u,hp,nf)
        frames.append([sha(raw(f)),a,i,c,w,d,sha(raw(nf))])
        if s is not None:compare(g,s,u,nf)
        hp-=c;f=nf
    f,=p(**inp);assert sha(raw(f))==v['public']
    g=Game6(f);hp=f['board']['hp'];s=g.init;fullpool(u,g)
    act(v['idx']);assert sha(raw(f))==v['reveal']
    if v['pick']is not None:act(v['pick'])
    assert list(catalog())[s[139]-1]==v['name']
    if delayed:
        for j in range(5):
            if not s:break
            act(f['detail'].index('EndTurn'))
            if s is not None and playcard(f,v['name']):break
    available=playcard(f,v['name']) if s else []
    if available:
        act(available[0])
        if s and f['board']['choice']:act(0)
    return dict(tape=tape,events=frames,played=bool(available),name=v['name'],source=v['source'],delay=delayed)
def checkarm(tag):
    parent6();p=Probe('g3');out=[];err=[]
    try:
        with worker(tag)as u:
            for v in read(Z/'lead.gz')['arms']:
                for delay in (False,True):
                    try:out.append(trace(p,u,v,delay))
                    except Exception:
                        exc=sys.exc_info()[2];t=exc
                        while t.tb_next and t.tb_frame.f_code.co_name!='act':t=t.tb_next
                        local=t.tb_frame.f_locals
                        z=dict(name=v['name'],source=v['source'],delay=delay,exception=traceback.format_exc()[-1800:],inp=v['inp'],tape=local.get('tape'),nf=local.get('nf'),f=local.get('f'))
                        err.append(z)
                        if len(err)<=4:print(v['name'],delay,z['exception'][-930:])
                        if u.p.poll()is not None:break
                if u.p.poll()is not None:break
    finally:p.close()
    print('tested',len(out),Counter((t['source'],t['delay'],t['played'])for t in out),len(err),Counter(t['name']for t in err))
    save('test/'+tag+'.gz',dict(ok=out,errors=err))
if __name__=='__main__':checkarm(sys.argv[1])
