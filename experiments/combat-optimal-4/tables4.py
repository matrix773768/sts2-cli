"""Tables from the pre-registered design, with exact rational comparisons."""
from verify4 import *
from statistics import mean,median
from online4 import eps
def sign(l,u):return 'positive'if l>0 else 'negative'if u<0 else 'zero'if l==u==0 else 'touch'if l==0 or u==0 else 'open'
def cid(i,a):return 'O'+str(order.index(i))+'-'+str(a).zfill(2)
def ids():return cases()+[(0,29),(0,30)]
def aggregate(v):
    return (sum(F(p[0])for p in v.values())/len(v),sum(high(p[1])for p in v.values())/len(v),sum(F(p[2])for p in v.values())/len(v))
def rv(i,a,t):return K/f'review/{cell(i,a)}/d{t:02}.json'
def levels(i,a):
    ys=composed(i,a);k=0;cpu=wall=0;res=[];first={};previous={}
    prev={key:[0,math.inf]for key in [rid(g)for g in roots(i)]}
    for y in ys:
        wall+=y['wall'];cpu+=y['cpu'];z=y['stats'];w=gap(y)
        assert set(y['v'])==set(prev)
        for key,(l,u,m)in y['v'].items():
            assert prev[key][0]<=F(l)<=high(u)<=prev[key][1] and 0<=F(m)<=1
            if l==u:assert F(m)==0
            prev[key]=interval([l,u])
        l,u,m=aggregate(y['v'])
        pre=dict(i=i,a=a,entry_count=len(prev),checkpoint=k,t=y['t'],engine=y['engine'],reset=y.get('reset',1),bits=y['bits'],states=z[9],hits=z[1],hands=z[2],cuts=z[3],legal_tested=z[4],merged=z[5],evaluated=z[6],reveals=z[7],random_intents=z[8],template_keys=z[10],peak_MB=y['peak']/1e6,host_MB=y['hostPeak']/1e6,cpu_s=y['cpu']/1e9,wall_s=y['wall']/1e9,inside_s=y['ns']/1e9,total_wall_s=wall/1e9,total_cpu_s=cpu/1e9,L=l,U=u,width=u-l,worst=w,finite=sum(1 for ll,uu,mm in y['v'].values()if uu!='inf'),mass=m,sha=sha(raw(y)))
        res.append(pre);k+=1
        for key,wid in [(key,high(v[1])-F(v[0]))for key,v in y['v'].items()]+[('weighted',u-l),('worst',w)]:
            for goal,e0 in eps.items():
                if wid<=e0 and (key,goal)not in first:
                    p,ms,r=previous.get(key,('','',''))
                    first[key,goal]=(p,ms,r,y['t'],wall/1e9,cpu/1e9,wid)
            previous[key]=y['t'],wall/1e9,wid
    times=[]
    for key in [*prev,'weighted','worst']:
        for goal in eps:
            p,ms,r,t,w,c,d=first.get((key,goal),(*previous[key],'','','',''))
            times.append(dict(i=i,a=a,root=key,threshold=goal if goal!='state'else 'EXACT',prev_t=p,prev_wall_s=ms,prev_gap=r,t=t,wall_s=w,cpu_s=c,gap=d,attained=int(t!=''),total_including_fail_s=w if t else wall/1e9))
    return res,times
def collect(items,strict=True):
    out=defaultdict(list)
    for i,a in items:
        rows,z=levels(i,a);out['DEPTH']+=rows;out['PRECISION']+=z
        y=composed(i,a)[-1];t=y['t'];p=proof(i,a);d=rv(i,a,t);h=pathkey(i,a)
        if strict:assert p.exists()and d.exists()and h.exists(),(i,a)
        doc=read(p)if p.exists()else {};reader=read(d)if d.exists()else {};upper=read(h)if h.exists()else {}
        if reader:
            assert reader['parent']==sha(raw(y)) and reader['v']=={k:v[:2]for k,v in y['v'].items()}
        if doc:
            assert doc['parent']==sha(raw(y))and all(doc['regenerated']['v'][k][:2]==v[:2]for k,v in y['v'].items())
        if upper:
            assert upper['source']==hashfile(p) and upper['graph_hash']==hashfile(K/upper['graph_file'])
        plays={x['k']:x for x in upper.get('witness',[])}
        tag='EXACT'if gap(y)==0 else 'BOUNDED'if gap(y)<math.inf else 'OPEN'
        if strict:assert len(plays)==rows[-1]['finite']
        for k,(l,u,m)in y['v'].items():
            w=plays.get(k,{})
            out['ROOTS'].append(dict(i=i,a=a,enc=IDS[i],deck=DECKS[a],root=k,weight=F(1,len(y['v'])),lower=l,upper=u,status='EXACT'if l==u else 'BOUNDED'if u!='inf'else 'OPEN',t=t,mass=m,first=next((x['t']for x in z if x['threshold']=='EXACT'and x['root']==k),''),reader=hashfile(d)if reader else '',graph=upper.get('graph_hash',''),witness_seed=w.get('seed',''),loss=w.get('loss',''),death=w.get('c',{}).get('death',0)if w else '',digest=w.get('digest','')))
        r=rows[-1]
        out['MATRIX'].append(dict(i=i,a=a,enc=IDS[i],deck=DECKS[a],id=cid(i,a),status=tag,n=r['entry_count'],t=t,L=r['L'],U=r['U'],display=float(r['L']),worst=r['worst'],solve_s=r['total_wall_s'],cpu_s=r['total_cpu_s'],peak_MB=max(x['peak_MB']for x in rows),review_s=reader.get('wall',0)/1e9,review_cpu=reader.get('cpu',0)/1e9,review_peak_MB=reader.get('peak',0)/1e6,review_states=reader.get('stats',[0])[-1],review_visits=reader.get('stats',[0])[0],reader=reader.get('engine',btag(a,t)if reader else ''),regen_s=doc.get('regenerated',{}).get('wall',0)/1e9,graph_s=doc.get('cost',{}).get('wall',0)/1e9,force_s=upper.get('audit',{}).get('wall',0)/1e9,graph_states=upper.get('count',0),graph=upper.get('graph_file',''),witness=len(plays),paired=int(records(i,a).exists()),online=int(any((K/'online').glob(cell(i,a)+'-*-state.gz'))),old=int(i==7 and a in g1)))
        del doc
    return out
def bounds(items):
    return {(i,a):aggregate(composed(i,a)[-1]['v'])[:2]for i,a in items}
def dif(x,y):return x[0]-y[1],x[1]-y[0]
def combine(x,y):return x[0]+y[0],x[1]+y[1]
def report(v):
    marg=[];inter=[];rank=[];flips=[]
    for i in order:
        for x in range(7):
            options=[]
            for y in range(1,7):
                z=COMB.index(tuple(sorted(COMB[x]+COMB[y])))
                if (i,x)not in v or (i,z)not in v:continue
                base,add=v[i,x],v[i,z];m=dif(base,add)
                marg.append(dict(i=i,have=x,take=y,after=z,Va_L=base[0],Va_U=base[1],Vab_L=add[0],Vab_U=add[1],m_L=m[0],m_U=m[1],sign=sign(*m),display=float(m[0])))
                options.append((y,z))
                if x and x<=y and (i,y)in v:
                    q=dif(combine(base,v[i,y]),combine(v[i,0],add))
                    d=dict(i=i,a=x,b=y,ab=z,interaction_L=q[0],interaction_U=q[1],sign=sign(*q),display=float(q[0]))
                    for k,name in [(x,'aa'),(y,'bb')]:
                        u=COMB.index(COMB[k]*2)
                        w=dif(v[i,u],add)if(i,u)in v else ('','')
                        d.update({name+'_minus_ab_L':w[0],name+'_minus_ab_U':w[1],name+'_sign':sign(*w)if w[0]!=''else 'NA'})
                    inter.append(d)
            if not options:continue
            for label,menu in [('complete'if len(options)==6 else 'partial',[(0,x)]+options)]+([('H or R',[(0,x),(1,7),(4,10)])]if x==1 else []):
                ranked=sorted(menu,key=lambda row:v[i,row[1]][0])
                for j,(y,z)in enumerate(ranked):
                    certified=all(v[i,z][1]<v[i,w][0]for _,w in ranked if w!=z)
                    rank.append(dict(i=i,have=x,menu=label,take=y,after=z,order_by_L=j+1,best=int(certified),L=v[i,z][0],U=v[i,z][1],loss=float(v[i,z][0])))
    old=defaultdict(F)
    for r in csv.DictReader((PAR/'ROOTS.csv').open()):
        j,k=int(r['i']),int(r['a'])
        if j in (1,2) and k<=27:
            assert r['lower']==r['upper'];old[j,k]+=F(r['weight'])*F(r['lower'])
    for i,j in [(7,1),(19,2)]:
        for x in range(7):
            opts=[(0,x)]+[(q['take'],q['after'])for q in marg if q['i']==i and q['have']==x]
            for (a,u),(b,w)in combinations(opts,2):
                if (j,u)not in old or(j,w)not in old:continue
                m=old[j,u]-old[j,w];q=dif(v[i,u],v[i,w])
                flips.append(dict(normal=i,weak_parent=j,have=x,candidate_a=a,candidate_b=b,weak_A_minus_B=m,normal_L=q[0],normal_U=q[1],strict_flip=int((m>0 and q[1]<0)or(m<0 and q[0]>0))))
    return dict(MARGINAL=marg,INTERACTION=inter,MENU=rank,FLIP=flips)
def ladder(m):
    data={(x['i'],x['a']):x for x in m}
    out=[]
    for name,items in list(targets.items())+[('challenge',[(0,29),(0,30)])]:
        rows=[data[k]for k in items if k in data]
        none=[cid(*k)for k in items if k not in data]
        exact=[q for q in rows if q['status']=='EXACT']
        out.append(dict(tier=name,plan=len(items),attempted=len(rows),finite=sum(x['status']!='OPEN'for x in rows),exact=len(exact),new_exact=sum(1-x['old']for x in exact),executable=sum(q['witness']==q['n']for q in rows),checked=sum(q['review_states']>0 and q['graph_states']>0 for q in rows),roots=sum(q['n']for q in rows),policy=sum(q['paired']for q in rows),online=sum(q['online']for q in rows),unsupported=0,not_run=len(none),missing=' '.join(none),nonexact=' '.join(q['id']for q in rows if q['status']!='EXACT'),attempts=' '.join(q['id']for q in rows)))
    return out
def alltables():
    data=collect(ids());data.update(report(bounds(ids())));data['LADDER']=ladder(data['MATRIX']);return data
if __name__=='__main__':
    for k,v in alltables().items():table(k,v);print(k,len(v),flush=True)
