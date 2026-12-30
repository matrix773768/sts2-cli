"""Forced fragments in common environments. No outcome-weighted root selection."""
from sumss import *
from strongss import results
from fixedss import sample
from math import sqrt
def fetch(version,n,cheap=False):
    directory=OUT/'cont'/version
    design=get(f'cont/{version}/plan.json')
    out={};seen=set()
    labels=design['compare'].split(',')
    if version=='hc':assert design['compare']==locked()['compare']and design['domain']==31
    elif version=='rc':assert design['domain']==43
    for j,e in enumerate(design['rows']):
        key=e['r']['key']
        assert list(e['items'])==labels and e['ids']==unique([t[0]for t in e['items'].values()])
        assert len(e['ids'])>1 and e['base']==(0xdf<<56)+(design['domain']<<44)+(j<<28)
        idx={s:e['ids'].index(i)for s,(i,h)in e['items'].items()}
        data=[];offset=0
        for f in sorted((directory/('cheap'if cheap else 'full')).glob(key+'-*.gz')):
            q=read(f);x=q['record']
            assert x['ids']==e['ids']and x['menu']==e['menu']and q['tag']=='judge1'
            assert x['roll']==cheap and q['key']==key and q['offset']==offset
            assert x['start']==e['base']+(offset<<12) and len(x['runs'])==q['n']
            for row in x['runs']:
                mid=e['base']+(offset<<12)
                assert mid not in seen;seen.add(mid)
                offset+=1
                assert len(row)==len(e['ids'])
                for h,pay,edge,d,draw,pots,checksum,ns,_ in row:
                    assert (h is None or 0<=h<=255) and 0<=pay and 0<=draw<4096 and edge>=d>0 and ns>0
                data.append(row)
        assert offset==n
        if version=='hc':
            maps={}
            for name,(i,h)in e['items'].items():
                typ,m,s=name.split('@')
                f=OUT/'fixed'/typ/(key+'.gz')
                if typ not in maps:
                    x=read(f)
                    assert menu(x)==e['menu']
                    maps[typ]=(digest(f),ledger(x))
                assert maps[typ][0]==h and maps[typ][1][int(m)][int(s)]==i
        out[key]=(idx,data,e)
    total=sum(len(t[1])*len(t[2]['ids'])for t in out.values())
    failures=sum(any(q[0]is None for q in row)for _,v,_ in out.values()for row in v)
    return out,labels,total,failures
def change(rec,a,b):
    idx,raw,plan=rec
    pairs=[(v[idx[a]],v[idx[b]])for v in raw]
    if any(x[0]is None or y[0]is None for x,y in pairs):return None
    d=[u(y[0])-u(x[0])for x,y in pairs]
    gap=mean(d)
    se=sqrt(max(0.,mean(t*t for t in d)-gap*gap)/(len(d)-1))
    survivors=[y[1]-x[1] for x,y in pairs if x[0]and y[0]]
    return dict(du=gap,hp=mean(y[0]-x[0]for x,y in pairs),paid=mean(y[1]-x[1]for x,y in pairs),
        rescue=sum(x[0]==0<y[0]for x,y in pairs),lost=sum(y[0]==0<x[0]for x,y in pairs),se=se,
        survived=len(survivors),net=sum(survivors),pot=mean(y[5]-x[5]for x,y in pairs),
        oldU=mean(u(x[0])for x,y in pairs),newU=mean(u(y[0])for x,y in pairs))
def impact(version,n):
    n=int(n)
    full,labels,num,failed=fetch(version,n)
    cheap,k,cq,cf=fetch(version,n,True)
    assert k==labels and cq==num
    print(version,len(full),len(labels),num,failed,cf)
    comparisons=list(zip([labels[0]]*(len(labels)-1),labels[1:]))
    if version=='hc':
        comparisons+=[(labels[6],labels[7]),(labels[7],labels[1]),(labels[4],labels[1]),(labels[5],labels[1])]
    else:comparisons+=[(labels[1],labels[2])]
    roots=sample('held')
    assert len(roots)==519
    detail=[];rows=[]
    for a,b in comparisons:
        allrows=[];gaps=0
        slot=[]
        for r in roots:
            key=r['key']
            x=dict(key=key,cell=r['cell'],donor=r['donor'],a=a,b=b)
            if key not in full or full[key][0][a]==full[key][0][b]:
                allrows.append(dict(**x,du=0.,hp=0.,paid=0.,cheap=0.,wins=0.,book=0.,pot=0.,diff=0))
                continue
            y=change(full[key],a,b);z=change(cheap[key],a,b)
            if y is None or z is None:gaps+=1;continue
            v=full[key][2]['items']
            old=v[a][0];new=v[b][0]
            prices=get('price/hp/'+key+'.gz')
            panel=prices['trace']['book'][2]
            diff=mean(u(t[new])-u(t[old])for t in panel)
            counts=dict(**x,first=old,other=new,diff=1,**y,wins=(y['rescue']-y['lost'])/n,
                cheap=z['du'],cheap_se=z['se'],book=diff,cheapPos=int(z['du']>0),oppose=int(y['du']*z['du']<0),
                approxPos=int(y['du']>1.96*y['se']),approxNeg=int(y['du']< -1.96*y['se']))
            assert abs(counts['du']-counts['hp']-48*counts['wins'])<1e-9
            detail.append(counts);slot.append(counts);allrows.append(counts)
        for g,subset in [('all',allrows),('changed',slot),('Boss', [q for q in allrows if q['cell'].endswith('Boss')]),
                         ('short',[q for q in allrows if not q['cell'].endswith('Boss')])]:
            if not subset:continue
            active=[h for h in subset if h['diff']]
            total=sum(t['survived']for t in active)
            summed=sum(t['du']for t in subset)
            m=max((abs(t['du'])for t in active),default=0.)
            winner=next((t['key']for t in active if abs(t['du'])==m),'')
            team=sorted(set(z['donor']for z in subset))
            loo=[mean(h['du']for h in subset if h['donor']!=subject)for subject in team]if len(team)>1 else [0.]
            row=dict(version=version,a=a,b=b,cohort=g,roots=len(subset),donors=len(team),n=n,changed=len(active),
                     unpriced=gaps,**interval(subset,'du'),**interval(subset,'hp'),**interval(subset,'wins'),
                     **interval(subset,'cheap'),**interval(subset,'book'),**brief(subset,'paid pot'),
                     both=total,commonPaid=fmt(sum(t['net']for t in active)/total)if total else None,
                     improve=sum(t['du']>0 for t in active),worse=sum(t['du']<0 for t in active),
                     tie=sum(t['du']==0 for t in active),pos=sum(t['approxPos']for t in active),
                     neg=sum(t['approxNeg']for t in active),rescue=sum(t['rescue']for t in active),
                     lost=sum(t['lost']for t in active),opposed=sum(t['oppose']for t in active),
                     total=fmt(summed),outlier=winner,maxAbs=fmt(m),minLOO=fmt(min(loo)),maxLOO=fmt(max(loo)))
            rows.append(row)
            if g=='all':print(a,b,row['changed'],row['du'],row['du_lo'],row['du_hi'],row['book'],row['rescue'],row['lost'])
    name=version.upper()
    output(name+'_IMPACT',rows)
    output(name+'_DETAIL',[{k:fmt(v,6)if isinstance(v,float)else v for k,v in z.items()}for z in detail])
    return rows
if __name__=='__main__':impact(*sys.argv[1:])
