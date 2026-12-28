"""Cold, standard-library consumer. All computations from public graph records.
Monetary amounts are nano-HP except F/H prefix debits (integer HP). Probability
uses the original IEEE word. No calls to the scheduler, simulator or evaluator.
"""
import struct,math,sys,json,gzip
from collections import Counter,defaultdict

def prob(y):
    p,=struct.unpack('>d',y[19].to_bytes(8,'big'))
    assert 0<p<=1+1e-10 and abs(y[4]-p*1e12)<0.51
    return p
def close(x,y,tol=4.1):
    assert x==y or abs(x-y)<tol,(x,y)
def inspect(packet):
    data=packet['data']
    n=data['N'];f=data['F'];k=data['K'];h=data['H'];p=data['P']
    flags=packet['cfg']
    assert flags['mode']!=3
    z=Counter()
    assert p[0][1:]==packet['header']['state']
    assert len({tuple(a[5:])for a in k})==len(k)
    assert len(n)==len(p)==data['D'][0][20]
    assert len(k)==data['I'][0][4]
    for t,r in enumerate(k):
        assert t==r[0]and len(r)==392
        if r[1]in (1,2,5,6):assert r[3]>0
        else:assert not any(r[2:5])
    for t,(x,r)in enumerate(zip(n,p,strict=True)):
        assert t==x[0]==r[0] and r[1:]==k[x[5]][5:]and len(r)==388
    ids=defaultdict(list);limits={};headers={};offs={};edges=defaultdict(list)
    for x,y,b in zip(f,h,data['L'],strict=True):
        assert x[:2]==y[:2]==b[:2] and len(y)==393
        i,j=x[:2]
        assert j==len(ids[i])and x[4]>=0 and x[3]>0
        ids[i].append(x);headers[i,j]=y;limits[i,j]=b[2:];offs[i,j]=x
        assert y[5]<=x[4] and x[9]==(3 if x[7]else int(bool(y[2])))
    parent={};direct=[];proxy=Counter()
    for y in data.get('O',[]):
        i,j,l,signature,_,via,*_=y;target,source=y[11:13]
        assert y[10]==len(edges[i,j])and via>=0 and headers[i,j][2]>0
        wt=prob(y)
        if l>=0:
            assert i<l and n[i][1]+1==n[l][1] and l not in parent
            parent[l]=i,j
            assert n[l][5]==target and n[l][3]==signature
            close(n[i][4]*wt,n[l][4],1.01)
            close(y[14],ids[l][n[l][2]][-1])
            route=k[target][1]
            if route in (5,6):
                assert flags['por']//1000 and target==source
                assert len(ids[l])==1 and ids[l][0][2:5]==k[target][2:5]
                assert ids[l][0][5]>=2 and ids[l][0][6]==1
                z['pauses']+=1
            else:assert route==3
        elif l==-1:
            assert target==source and k[target][1]==4 and y[13]==y[14]==0
        else:
            assert l==-2 and y[13]==y[14]and target!=source and k[target][1]==3
        edge=(wt,y)
        edges[i,j].append(edge)
        if target==source and l>=0:direct.append((edge,l))
        if target!=source:
            proxy['reopened'if l>=0 else'unpriced']+=1
        assert source<len(k)
    assert len(parent)+1==len(n)
    assert sum(map(len,edges.values()))==data['D'][0][23]
    for key,a in offs.items():
        law=edges.get(key,[])
        assert bool(law)==(a[9]==1)
        if law:
            close(math.fsum(w for w,_ in law),1,2e-10)
            assert len(set(y[11]for _,y in law))==len(law)
    # Simulate the visibility of proposals and refinements. Every reprice
    # starts at the root and computes the whole installed tree from scratch.
    events=data['U'];length={i:len(q) for i,q in ids.items()}
    length[0]=data['V'][0][-1]
    for rec in reversed(events):
        if rec[0]==5:
            _,i,j,b=rec[:4];assert length[i]==b and j<b
            length[i]=j
    for (wt,y),l in direct:
        close(y[13],min(q[8]for q in ids[l][:length[l]]))
    opened=set();relinked=set()
    def recompute(i,final=False):
        values=[];los=[];his=[]
        for j in range(length[i]):
            o=ids[i][j];cost=o[4]*1e9
            v=o[8];lo=cost;hi=cost if o[7]else math.inf
            if (i,j)in opened:
                v=hi=cost
                for w,y in edges[i,j]:
                    l=y[2]
                    if l==-1:tail=low=high=0
                    elif y[11]!=y[12]and(i,j,y[10])not in relinked:
                        tail=y[13];low=0;high=math.inf
                    else:
                        assert l>i
                        tail,low,high=recompute(l,final)
                    v+=w*(y[5]+tail)
                    lo+=w*(y[5]+low)
                    hi+=w*(y[5]+high)
            values.append(v);los.append(lo);his.append(hi)
            if final:
                close(v,o[10]);lb,ub=limits[i,j]
                close(lo,lb);close(hi,math.inf if ub<0 else ub)
                assert lb<=o[10]+1 and (ub<0 or ub>=o[10]-1)
                z['finite_upper']+=ub>=0;z['actions']+=1
        if final:close(values[n[i][2]],min(values))
        if i==0:return values
        return min(values),min(los),min(his)
    last=-1;time=-1
    for step,row in enumerate(events):
        mode,i,j,b,fuel,count,win,runner,best,gap=row[:10]
        assert fuel>=time;time=fuel
        if mode==1:
            if i==0 and j==length[0]:length[0]+=1
            assert j<length[i] and (i,j)not in opened
            assert headers[i,j][2]==count
            opened.add((i,j))
        elif mode==2:
            assert (i,j)in opened and (i,j,b)not in relinked
            y=edges[i,j][b][1]
            assert y[2]>=0 and y[11]!=y[12]
            relinked.add((i,j,b))
        elif mode==4:
            assert i==0 and j==length[i] and ids[i][j][7]
            length[i]+=1
        elif mode==5:
            assert length[i]==j and j<b<=len(ids[i])
            length[i]=b
        else:assert mode==0
        values=recompute(0)
        for a,c in zip(values,row[10:],strict=True):close(a,c)
        close(values[win],min(values));close(best,values[win])
        close(values[runner],sorted(values)[int(len(values)>1)])
        close(gap,values[runner]-values[win],8.1)
        z['flips']+=last>=0 and win!=last
        z['checks']+=len(values);last=win
    final=recompute(0,True)
    assert len(opened)==len(edges)==data['D'][0][21] and len(relinked)==proxy['reopened']
    assert z['actions']==len(f) and last==n[0][2]==data['D'][0][2]
    close(min(final),data['D'][0][9])
    # Integrate a separate condition policy per candidate. Fixed outcomes
    # do not add decision depth. Never sum the mass of alternative actions.
    for ix,out in enumerate(data['M']):
        seen=Counter();front=[(0,ix,0,1.)]
        while front:
            i,j,dep,w=front.pop();o=ids[i][j];seen[64]+=o[4]*w
            if o[7]:
                seen[10+dep]+=w;continue
            if (i,j)not in opened:
                seen[(19 if i and len(ids[i])==1 else 37)+dep]+=w
                seen[63]+=w*(o[8]/1e9-o[4]);continue
            for q,y in edges[i,j]:
                mass=q*w;l=y[2];seen[64]+=mass*y[5]/1e9
                for idx,m in enumerate([6,7,8,9,15,16,17,18]):seen[55+idx]+=mass*y[m]/1e6
                if l==-1:seen[10+dep]+=mass
                elif l==-2:
                    seen[28+dep]+=mass;seen[63]+=mass*y[13]/1e9
                else:
                    d=dep
                    route=k[n[l][5]][1]
                    if route in (5,6):seen[57+route-5]+=mass
                    if len(ids[l])>1:
                        d+=1;seen[1+d]+=mass
                        if sum(v[2]!=0 for v in ids[l])>1:seen[46+d]+=mass
                    front.append((l,n[l][2],d,mass))
        close(sum(seen[t]for t in range(10,46)),1,2e-10)
        close((seen[63]+seen[64])*1e9,final[ix])
        assert ix==out[0]and len(out)==65
        for t in range(1,len(out)):
            close(seen[t],out[t]/1e12,2e-5 if 55<=t<63 else 1.1e-8)
    return dict(z,**proxy,states=len(k),nodes=len(n),laws=len(edges),atoms=len(data.get('O',[])),transactions=len(events),
                rollbacks=data['D'][0][28],root_debits=len(final))
if __name__=='__main__':
    with gzip.open(sys.argv[1],'rt',encoding='utf8')as f:print(inspect(json.load(f)))
