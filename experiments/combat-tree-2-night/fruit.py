"""Sample public decisions before pricing. Audit-only fields stay in a sidecar."""
from reticket import *
from inspect2 import maps
from functools import lru_cache
import struct
VERSION='TREE2.public.1'
READER='v32'
def public(s):
    assert len(s)==387
    return dict(zones=[format(i,'032x')for i in s[:3]],x=bytes(s[3:]).hex())
def unpack_public(obj):
    assert set(obj)=={'zones','x'}
    a=[int(z,16)for z in obj['zones']]+list(bytes.fromhex(obj['x']))
    assert len(a)==387 and public(a)==obj
    return a
def asprob(o):
    return struct.unpack('>d',int(o[19]).to_bytes(8,'big'))[0]
def unpack_input(x):
    assert set(x)=={'code','opening','decision'}
    return dict(code=x['code'],state=unpack_public(x['opening'])),unpack_public(x['decision'])
def collect_nodes(h,r,c,verify=None):
    # Selection criteria use only the retained public tree, never labels.
    v=quote2(h,r,c,135)
    if verify:
        assert [f for f in v['F']if f[0]==0]==verify['F']and v['M']==verify['M']
    n,a,o=maps(v)
    l={(i,j):(low/1e9,up/1e9 if up!=-1 else None)for i,j,low,up in v['L']}
    added={u[1]:u[2]for u in v['U']if u[0]==5};added[0]=v['V'][0][-1]
    best,rival=v['U'][-1][6:8]
    assert best==n[0][1]
    tag={0:'opening'};cost={0:0.};mass={0:1.};parents={}
    missing=[]
    related=defaultdict(lambda:[0.,0,0.])
    for i in range(len(n)):
        assert abs(mass[i]-n[i][3]*1e-12)<1e-8
        for j,b in enumerate(a[i]):
            lane=('selected'if j==best else 'rival'if j==rival else 'alternative')if not i else tag[i]if j==n[i][1]else 'deviation'
            for y in o.get((i,j),()):
                p=asprob(y);link=y[2]
                bill=cost[i]+b[4]+y[5]*1e-9
                grp=related[i,j,y[12]]
                grp[0]+=p;grp[1]+=1
                if link>=0:
                    assert i<link and link not in parents
                    parents[link]=y;tag[link]=lane
                    cost[link]=bill;mass[link]=mass[i]*p
                elif link==-2:
                    grp[2]+=p
                    if lane in ('selected','rival'):missing.append((mass[i]*p,y,bill,lane))
    assert len(parents)==len(n)-1
    @lru_cache(None)
    def measure(i,j):
        f=a[i][j]
        if f[9]!=1:
            k=0 if f[7]else 1 if len(a[i])>1 else 2
            values=[0.]*4;values[k]=1.
            return values,[],f[4],f[-1]/1e9-f[4]
        z=[0.]*4;deep=[0.]*9;paid=f[4];future=0.
        for y in o[i,j]:
            p=asprob(y);child=y[2];paid+=p*y[5]*1e-9
            if child<0:
                z[0 if child==-1 else 3]+=p;future+=p*y[14]*1e-9
            else:
                side,reach,d,t=measure(child,n[child][1])
                paid+=p*d;future+=p*t
                for m in range(4):z[m]+=p*side[m]
                step=int(len(a[child])>1)
                if step:deep[0]+=p
                for k,y0 in enumerate(reach):
                    if y0:deep[k+step]+=p*y0
        assert abs(paid+future-f[-1]/1e9)<1e-6 and abs(sum(z)-1)<1e-7
        while deep and deep[-1]<1e-15:deep.pop()
        return z,deep,paid,future
    def start(i):return min(range(len(a[i])),key=lambda j:a[i][j][8])
    ranked=[i for i in range(1,len(n))if len(a[i])>1 and any(f[9]==1 for f in a[i])]
    picked=[];seen=set()
    def choose(role,pool,order):
        z=[i for i in pool if n[i][4]not in seen]
        if not z:return
        k=min(z,key=order);seen.add(n[k][4]);picked.append((role,k,n[k][4],parents[k],cost[k],mass[k],tag[k]))
    for label in ('selected','rival'):
        choose(label,(i for i in ranked if tag[i]==label),lambda i:(-mass[i],i))
    choose('same',(i for i in ranked if start(i)==n[i][1]and a[i][start(i)][9]==1),lambda i:(-mass[i],i))
    choose('rare',(i for i in ranked if mass[i]<=.01),lambda i:(number('rare example',n[i][2]),i))
    choose('shallow',(i for i in range(1,len(n))if len(a[i])>1 and all(x[9]==0 for x in a[i])),lambda i:(-mass[i],i))
    if missing:
        p,y,bill,lane=max(missing,key=lambda x:x[0])
        picked.append(('proxy',None,y[11],y,bill,p,lane))
    ids=[p[2]for p in picked]
    t=send(h,'vine',r,*c.vec(256),0,0,*r['state'],len(ids),*ids)
    assert t['F']==a[0] and v['M']==t['M']
    assert [q[0]for q in t.get('K2',[])]==ids
    exported=[];audits=[]
    for index,((role,i,node,y,bill,p,lane),body) in enumerate(zip(picked,t.get('K2',[]),strict=True)):
        assert body[1]==3 and body[0]==y[11]
        gi,gj=y[:2];weight,count,remains=related[gi,gj,y[12]]
        incoming=dict(parent_action=gj,order=y[10],local=asprob(y),reach=p,via=y[5]*1e-9,
             group_size=count,group_mass=weight,group_pending=remains,representative=int(y[11]==y[12]),
             inherited=y[13]*1e-9,paid_path_mean=bill)
        actions=[]
        for j,f in enumerate(a.get(i,())):
            z,reach,paid,tail=measure(i,j)
            oid=f[9];lo,hi=l[i,j]
            actions.append(dict(index=j,commands=code(f),prepaid=f[4],draw=f[5],turn=f[6],terminal=f[7],
                price0=f[8]*1e-9,price=f[-1]*1e-9,
                source={0:'unchanged.G1',1:'tree',3:'terminal'}[oid],
                extra=int(j>=added.get(i,999)),lo=lo,hi=hi,depth=len(reach),reach=reach,
                mass=dict(zip(['terminal','open','fixed','group'],z)),tree_payment=paid,forecast=tail))
        if i is None:
            assert role=='proxy'and not actions and y[2]==-2
            mark=dict(choice=None,first=None,value=None,initial=None)
        else:
            key=n[i][1];initial=start(i)
            assert y[2]==i and abs(y[14]*1e-9-actions[key]['price'])<1e-7
            mark=dict(choice=key,first=initial,value=actions[key]['price'],initial=actions[initial]['price0'])
        ph=dict(code=r['code'],opening=public(r['state']),decision=public(body[5:]))
        ident=sha(raw([ph,incoming,actions]))[:24]
        exported.append(dict(version=VERSION,id=ident,input=ph,
            evidence=dict(stratum=role,lane=lane,layer=n[gi][0]+1,incoming=incoming,menu=actions,
                scope='current retained menu only',**mark)))
        audits.append(dict(rank=r['rank'],donor=r['donor'],room=r['room'],id=ident,slot=index,
                 node=i,state=node,ancestor=gi,rep=y[12],hash=y[3]))
    return dict(records=exported,key=audits,trace=[v['D'],v['M'],v['B2']],first=best,rival=rival)
def generate(folder='fruit',tag=READER):
    c=limb()
    rows=rootset()
    keep(folder+'/spec.json',dict(version=VERSION,build=pin(executable(tag)),tag=tag,base=pin(executable(TAG)),
        model=verify_weight('G1'),cfg=asdict(c),keys=[r['key']for r in rows],
        selection='first two offers, stable, rare (<=1%), shallow, grouped. No external labelling before sample.'))
    with service(tag)as h:
        for r in rows:
            x=r['rank'];file=f'{folder}/samples/{x}.gz'
            if (OUT/file).is_file():continue
            guard()
            v=next(f for f in get('ladder/'+x+'.gz')['series']if f['budget']==c.fuel)
            sample=collect_nodes(h,r,c,v)
            save(file,sample)
            print(x,len(sample['key']),flush=True)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
