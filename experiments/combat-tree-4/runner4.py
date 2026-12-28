"""Raw trace, timing and offline ledger. Research process receives only public roots."""
from env4 import *
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from collections import Counter
import traceback
def group(g):return get('groups/'+g+'.gz')
def exe(tag):
    if tag=='v35p':return Z/'v35p/full.exe'
    if tag=='net3':return SRC/'serve.exe'
    p=OUT/'build'/tag/'serve.exe'
    assert digest(p)==get(p.parent/'meta.json')['sha']
    return p
def weights(names):
    lst=[]
    for a in names:
        p=model(a)if a in (51,173)else OUT/f'weights/{a}/model.bin'
        assert digest(p)==get(p.parent/'meta.json')['sha']
        lst.append(str(p))
    return os.pathsep.join(lst)
@contextmanager
def serve(tag,models=(),target=None):
    args=[exe(tag),G1]+([target]if target else [])
    with subprocess.Popen(args,env=dict(os.environ,MODELS_N5=weights(models)),stdin=-1,stdout=-1)as p:
        try:yield p
        finally:
            if p.poll()is None:p.stdin.close()
            code=p.wait()
            if code:print('subprocess',tag,code)
def line(seq):return (' '.join(map(str,seq))+'\n').encode()
def cfg(m=0,b=58):
    if m<0:return [0,0,0,0,0,0,60000,0]
    return [40,3+100*m,7 if b else 0,4,int(b*1000),0,60000,0]
def ask(p,r,cmd,args):
    a=line([cmd,*r['code'],*r['state'],*args])
    t=time.perf_counter_ns()
    p.stdin.write(a);p.stdin.flush()
    out=defaultdict(list)
    while True:
        line0=p.stdout.readline()
        if line0.startswith(b'Z '):
            out['wall']=time.perf_counter_ns()-t;out['ns']=int(line0[2:]);return dict(out)
        if not line0:raise RuntimeError('service stopped')
        h,*v=line0.split()
        out[h.decode()].append(list(map(int,v)))
def play(p,r,key,m=0,b=58,flags=0,state=None,force=None,alts=()):
    args=[*cfg(m,b),key,flags+2*(state is not None)+4*(force is not None),*(state or []),len(alts),*alts,*(force or [])]
    return ask(p,r,'tree4',args)
def roots(v):
    at=0;out=[]
    for h in v['H']:
        i,idx,n,init,path,l,c,code,win,draw,turn,choice,only,*s=h
        assert i==len(out)and len(s)==387
        a=v['A'][at:at+n];at+=n
        assert len(a)==n and [z[0]for z in a]==list(range(n))
        assert a[idx][9]<=min(z[9]for z in a)+1 and (path,l)==tuple(a[idx][19:21])
        u=a[idx]
        out.append(dict(id=i,s=s,idx=idx,n=n,init=init,path=path,l=l,c=c,code=code,win=win,draw=draw,turn=turn,
            choice=choice,only=only,a=a,z=u,same=(path,l)==tuple(u[1:3])))
    assert at==len(v['A'])
    return out
def ledger(v):
    assert v['B'][0][1]
    t=v['T'];h=v['H'];total=v['B'][0][0]
    assert len(h)==len(t)==len(v['P'])==len(v['L']) and sum(z[3]for z in t)==total
    out=roots(v)
    y=0
    for j in reversed(range(len(t))):
        z=t[j];u=out[j];law=v['P'][j]
        assert len(z)==26 and z[1:4]==[u[k]for k in ('path','l','c')]and z[22]==u['code']
        assert z[17]==(t[j+1][25]if j+1<len(t)else v['B'][0][2])
        assert z[19]>=0 and sum(v['L'][j][2::4])==z[19]
        assert not u['win']or z[19]==y==0
        if law[0]:
            assert law[1]==sum(law[3::3]) and z[18]>=0 and law[2+3*z[18]]==z[17]
            assert len(set(law[2::3]))==len(law[2::3])
        else:assert z[18]==-1 and law==[0,0]
        u.update(y=y,weak=z[19],law=law,obs=z[18],cv=correct(law,z[18]))
        y+=z[3]
    assert y==total
    return out
def correct(law,j):
    if not law[0]:return 0.
    return (sum(p*q for p,q in zip(law[3::3],law[4::3]))/law[1]-law[4+3*j])/1e9
def check(v):
    b=v['B'][0]
    assert b[0]==sum(x[3]for x in v.get('T',[]))+sum(x[2]for x in v.get('X',[]))
    return b[1]
def tape(v):return [z[1:3]for z in v.get('T',[])]
def pilot(tag,name,n):
    pins()
    data=group('pilot')
    with serve(tag)as p,serve('v35p')as v,serve('net3')as old:
        for i,r in enumerate(data[:n]):
            key=number('T4-pilot',r['entry'])
            a=play(p,r,key,flags=17);b=play(p,r,key);g=play(p,r,key,-1,0);direct=play(p,r,key,0,0)
            e=ask(old,r,'fight5',cfg()+[key,0,0])
            z=ask(v,r,'grove',cfg()+[key,0])
            assert a['B'][0][:3]==e['B'][0][:3]==z['B'][0] and b['B']==a['B']
            assert tape(a)==tape(b)==tape(e)==[k[3:5]for k in z['D']]
            assert all(x[:11]==y[:11]for x,y in zip(a['T'],e['T'],strict=True))
            l=ledger(a);check(g);check(direct)
            print(i,r['enc'],a['B'][0][:2],len(l),sum(bool(x['law'][0]) for x in l),round(a['wall']/1e6,2))
            save(f'{name}/{i}.gz',dict(i=i,key=key,entry=r['entry'],a=a,b=b,g=g,direct=direct,e=e,old=z))
if __name__=='__main__':pilot(sys.argv[1],sys.argv[2],int(sys.argv[3]))
