from clock4 import *
def pathkey(i,a):return K/f'forced/{cell(i,a)}.json'
def convert(rows):
    out=bytearray()
    for t,g,b,h,e,d,seq,c,u in rows:
        p=0
        for act in seq:p=p*16+ACT.index(act)
        out.extend([t,*g,*b,*h,e,d,p%256,p//256])
    return out
def rejects(f):
    try:f()
    except (AssertionError,ValueError,KeyError,IndexError):return True
    return False
def negative():
    r=read(proof(0,0));b=bytes(convert(r['graph']));a=0;t=r['t'];g=roots(0)[0]
    path=K/'check'
    for j,data in enumerate([b[36:],b+b[:36],b[:34]+bytes(2)+b[36:],b[:34]+bytes([0x66,0])+b[36:]]):
        f=path/f'bad{j}.bin';put(f,data)
        p=subprocess.run([K/'build'/('u'+btag(a,t)[1:])/'dp.exe',f],input=(' '.join(map(str,[1,a,t,*g,*deck(a)]))+'\n').encode(),capture_output=True)
        assert p.returncode and b'panicked' in p.stderr
    lab=Lab();n=r['witness'][0]['seed'];f=lab.start(n)
    assert rejects(lambda:origin(7,0,f))
    assert rejects(lambda:origin(0,4,f))
    h=counts(f['board']['hand']);b=counts(f['board']['bag'],True)
    assert rejects(lambda:boundary(0,g,h,b,3,0,['S1']))
    assert rejects(lambda:boundary(0,g,h,b,3,0,['R']))
    assert not matches(0,change(g,7,-1),f['board'])
    row=r['witness'][0];v=lab(seed=n,init=True,actions=row['tape']);lab.close()
    v[0]['board']['bag'].reverse()
    v[0]['board']['hand'].reverse()
    assert see(0,v[0],[g],deck(0))==(g,h,b)
    v[0]['board']['bag'][0][1]+=1
    assert rejects(lambda:see(0,v[0],[g],deck(0)))
    assert len(roots(7))==20 and all(s[1]!=s[2]for s in roots(7))
    assert len(roots(19))==12
    put(path/'negative.json',dict(graph=4,wrong_start=2,illegal_segment=2,artifact=1,wrong_draw=1,bag_order=1))
def force(i,a,write=True):
    f=proof(i,a);dest=pathkey(i,a)
    if write and dest.exists():return
    if write:
        while avail()<1.6e9+f.stat().st_size*150:time.sleep(12)
    st=tick()
    r=read(f);t=r['t'];y=composed(i,a)[-1]
    assert r['parent']==sha(raw(y))and t==y['t']
    assert r['roots']=={k:u for k,(l,u,m)in y['v'].items()if u!='inf'}
    if 'graph_file'in r:
        p=K/r['graph_file'];assert r['graph_hash']==hashfile(p)
        N=r['count']
    else:
        data=convert(r.pop('graph'));N=len(data)//36
        p=K/f'policy/{cell(i,a)}.bin'
        if write:put(p,bytes(data))
        else:assert hashfile(p)==sha(data)
        del data;gc.collect()
    lab=Lab()
    x=validate(p,i,a,t,r['roots'],lab);lab.close()
    assert N==x['count']
    for q,m in zip(r['witness'],x['witness'],strict=True):
        for k in ['tape','digest','k','loss','seed','c']:assert q[k]==m[k]
    if write:put(dest,dict(cost=elapsed(st),source=hashfile(f),**x))
    print('forced',cell(i,a),N,now(),flush=True)
if __name__=='__main__':
    if 'neg'in sys.argv:negative()
    if 'all'in sys.argv:
        for i,a in cases()+[(0,29),(0,30)]:
            if proof(i,a).exists():force(i,a)
    if 'read'in sys.argv:
        for i,a in cases()+[(0,29),(0,30)]:
            if proof(i,a).exists():force(i,a,False)
