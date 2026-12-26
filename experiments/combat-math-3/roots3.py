"""Replay only disclosed prefixes. Compare costs and complete next observation kernels."""
from ctx3 import *
def historical(s):
    j=next(j for j,p in enumerate(read(Z2/'battle.json'))if p['master']==s and p['enc']==7)
    path=f'war/main/{j:04}.gz'
    dg=hashfile(Z2/path)
    assert read(Z2/'war/main/done.json')['files'][str(Path(path))]==dg
    x=read(Z2/path)['items'][0];assert x['inp']==req(s,7,1)
    return x['runs'],path,dg
def state(v):return tuple(map(tuple,v[:3]))+tuple(v[3:])
def boundary(st,path):
    loss,outs,n,l=rules4.boundary(4,*st,path)
    def norm(g):
        v=list(g)
        for j in range(2):
            if not v[j+1]:v[3+j]=v[8+j]=0
        return tuple(v)
    return loss,[(turn,norm(g),b,h,e,d,str(F(w,n))) for turn,g,b,h,e,d,w in outs],l
def same(st,path):return sha(raw(boundary(st,path)[:2]))
def restore(s,p,left='plus',right='g6'):
    runs,path,dg=historical(s)
    pre=dict(s=s,ref=path,digest=dg,left=left,right=right,outcome={k:[v['loss'],v['dead']]for k,v in runs.items()})
    A,B=[runs[k]['row']for k in (left,right)]
    cuts={x['at']:x for x in B['log']['parts']}if right=='g6'else {}
    i=j=0;skipped=[];prefix=[]
    inp=req(s,7,1)
    f,=p(**inp);g=Game(f)
    while True:
        x=A['states'][i]
        st=bridge1.position(g,tuple(map(int,x['state'])))
        assert x['public']==sha(raw(f))
        if cuts:
            part=cuts[j]
            assert st==state(part['root'])
            b=part['path']
        else:
            assert st==bridge1.position(g,tuple(map(int,B['states'][j]['state'])))
            b=[]
        a=[];seq=[f]
        for n in range(6):
            frame=seq[-1];idx=A['tape'][i+n]
            a.append(frame['menu'][idx])
            if a[-1]in ('E','R'):break
            nf,=p(actions=[idx]);seq.append(nf)
            if 'board'not in nf:break
        fs=p(**inp,actions=B['tape'][:j]);fb=fs[-1];decoded=[]
        for n in range(6):
            idx=B['tape'][j+n];decoded.append(fb['menu'][idx])
            if decoded[-1]in ('E','R'):break
            fb,=p(actions=[idx])
            if 'board'not in fb:break
        if b:assert decoded==b
        b=decoded
        if same(st,a)!=same(st,b):
            n=0
            while a[n]==b[n]:n+=1
            x=A['states'][i+n];pos=bridge1.position(g,tuple(map(int,x['state'])))
            hp=64-sum(max(0,u-v)for z in A['states'][:i+n]for u,v in z['paid'])
            out=dict(**pre,at=i+n,alt_at=j+n,inside=n,root=pos,hand=dp.hand(pos[1]),bag=dp.hand(pos[2]),hp=hp,
                 public=sha(raw([pos,hp,sorted(seq[n]['menu'])])),menu=seq[n]['menu'],frame=x['public'],prefix=A['tape'][:i+n],
                 alt_prefix=B['tape'][:j+n],a=a[n:],b=b[n:],start=st,common=a[:n],skipped=skipped,
                 chosen=[boundary(pos,t[n:])for t in (a,b)],t=part['t']if cuts else 0,price=part if cuts else {},
                 quotes=[k['quote']for k in A['states'][i:i+len(a)]],states=[k['state']for k in A['states'][i:i+len(a)]])
            assert sha(raw(seq[n]))==x['public'] and out['a'][0]!=out['b'][0]
            return out
        if a!=b or A['tape'][i:i+len(a)]!=B['tape'][j:j+len(b)]:skipped.append([i,a,b])
        i+=len(a);j+=len(b)
        if i==len(A['tape']):return dict(**pre,skipped=skipped,equivalent=True)
        f=p(**inp,actions=A['tape'][:i])[-1]
def main():
    p=Probe('g3')
    for s in read(Z3/'open.json')['roots'][:int(sys.argv[1])]:
        for tag,arms in [('main',('plus','g6'))]+([('secondary',('c','plus'))]if s in (955071,959483,951744,986921,976563,979904)else []):
            file=f'{tag}/{s}.gz'
            if (Z3/file).exists():continue
            x=restore(s,p,*arms);put3(file,x)
            print(s,tag,x.get('at'),x.get('inside'),x.get('hand'),x.get('a'),x.get('b'),x.get('t'),x['skipped'])
    p.close()
if __name__=='__main__':main()
