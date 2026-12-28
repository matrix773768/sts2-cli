"""One boundary, one decision rule, unchanged original tree everywhere else."""
from attest7 import *
def options():
    return dict(full=param(post=23800,look=3,calls=4,near=97,gate=24),
        direct=param(post=23800,near=97,gate=24),
        target=param(post=2100,share=12,style=15,target=1,look=3,calls=4,near=97,gate=24))
def readboundary(p,base,rd,r,s,b=58,m=0):
    v=ask(p,r,'patch7',[*old.cfg(m,b),*s,8192])
    w,n,c,idx,d,nout,price,cost=v['Q7'][0]
    t=root(base,r,s,b,m)
    assert [w,n,c,idx]==[t[x]for x in ('path','l','c','idx')]
    fee,den,law=rd.segment(tuple(s),word(w,n))
    assert d==den and len(law)==nout==len(v['W7'])and c==fee
    assert law=={tuple(t[7:]):t[0] for t in v['W7']}
    return v
def orders(rows):
    for name,k in [
        ('mass',lambda x:-x['w']),('priced',lambda x:-x['w']*max(x['last'],0)),
        ('change',lambda x:-x['w']*abs(x['last']-x['first'])),
        ('positive',lambda x:(x['last']<=0,-x['w'])),
        ('small_positive',lambda x:(x['last']<=0,x['last'],-x['w']))]:
        yield name,sorted(rows,key=k)
def patch(tag):
    pins();r,s,z=pilot.diagnostic(392);lab='patch/'+tag
    with serve(tag)as p,old.serve('v1',MODELS)as base,ref()as alt:
        rd=Reader(alt,r);v=readboundary(p,base,rd,r,s)
        rootcost=v['Q7'][0][2];d=v['Q7'][0][4]
        assert rootcost==1 and d==1584
        save(lab+'/boundary.gz',dict(v=v,s=s,r=r,plans=options()))
        tree={n['k']:n for n in z['tree']}
        edges=tree[z['idx']]['links']
        codes={tuple(z['states'][k]):(k,w) for k,w in edges}
        assert len(codes)==len(v['W7'])==630
        dest=OUT/lab
        for i,(w,a,t,linked,actual,k,h,*u) in enumerate(v['W7']):
            f=dest/f'{i}.gz'
            if f.is_file():continue
            idx,wt=codes[tuple(u)];assert w==wt
            initial=tree[idx];cost=F(initial['value'])
            records={}
            for kind,par in options().items():
                if kind!='full'and not records['full']['v'].get('J7'):continue
                y=game(p,r,0,par,s=u)
                assert path(y['T'][0])==initial['path'] if not take(y)==0 else word(*y['J7'][0][6:8])==initial['path']
                x=dict(v=y,saved='0',strict='0')
                if take(y)==0:
                    j=y['J7'][0]
                    assert j[2]in (1,5)
                    cert=confirm(p,base,alt,r,u,par,58,0,j)
                    assert F(cert['fixed_L'])<=cost
                    x.update(cert=cert,saved=str(cost-F(cert['value'])),strict=cert['guarantee'])
                    second=game(p,r,8124,par,s=u);assert y['J7']==second['J7']and y['K7']==second['K7']
                    print(i,idx,w,kind,j[2],cert['guarantee'])
                records[kind]=x
            save(f,dict(w=w,first=a,last=t,linked=linked,actual=actual,idx=idx,cost=str(cost),records=records,i=i))
    rows=[get(f'{lab}/{i}.gz')for i in range(630)];out=[];gains=[]
    start=F(rootcost)+sum(F(x['w'],d)*F(x['cost'])for x in rows)
    assert start==F(z['summary']['base'])
    for kind in options():
        for x in rows:
            e=x['records'].get(kind,x['records']['full']);y=e['v']
            if take(y)!=None:
                j=y['J7'][0]
                gains.append(dict(arm=kind,index=x['idx'],rank=x['i']+1,mass=x['w'],d=d,ts=j[2],first=e['cert']['actual_first'],
                     old_first=e['cert']['tree_first'],in_menu=e['cert']['in_menu'],strict=e['strict'],delta=e['saved'],value=e['cert']['value'],calls=j[23]))
        for scheme,order in orders(rows):
            for n in (1,4,8,16,32,37,64,128,256,512,630):
                budget=order[:n];y=[t['records'].get(kind,t['records']['full'])for t in budget]
                gain=sum(F(t['w'],d)*F(a['saved'])for t,a in zip(budget,y))
                cert=sum(F(t['w'],d)*F(a['strict'])for t,a in zip(budget,y))
                assert 0<=cert<=gain<=start-F(z['summary']['minimum'])
                out.append(dict(kind=kind,ranking=scheme,n=n,weight=sum(t['w']for t in budget),den=d,strict=str(cert),base=str(start),now=str(start-gain),
                     improved=str(gain),patches=sum(F(a['strict'])>0 for a in y),spent_ms=sum(a['v']['wall']for a in y)/1e6,
                     patch_ms=sum(m[-1]for a in y for m in a['v'].get('M7',[]))/1e6,
                     lazy_ms=sum(t['w']*sum(m[-1]for m in a['v'].get('M7',[]))for t,a in zip(budget,y))/d/1e6))
                if n==630 and scheme=='mass':print(kind,out[-1])
    table('PARTIAL'+tag+'.csv',out);table('PATCH'+tag+'.csv',gains)
if __name__=='__main__':patch(sys.argv[1])
