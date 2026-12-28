"""Materialize portable DEV data and compare identical menus with two held continuations."""
from savour import *
import nodeview
from clust2 import boot
def envelope(z):
    t=get(z+'/prices.json')
    return dict(controller='TREE-2 mode40, 100k',vector=Setup(**t['cfg']).vec(),
          rule=get(t['tag']+'/build.json')['source'],model=verify_weight('G1'),reader=t['host'],ticket_domain=t['stream'],
          target='future paid HP, positive debits, before healing',continuation=['G1','Tree'],role='historical DEV only',
          observer='public decision only',action='locked listed fragment, then replan at each new boundary')
def pack(q,p,dst):
    out=dict(q,protocol=p,repayment=None)
    menu=q['evidence']['menu']
    if menu:
        k=q['id'];costs=get(dst+'/bill/'+k+'.gz')
        assert costs['key']==k and costs['shifts']==[number(p['ticket_domain'],k,i)for i in range(costs['n'])]
        m=len(menu)
        indexed={(i,j,t):paid for i,j,t,paid,*later in costs['labels']}
        assert len(indexed)==m*2*costs['n']==len(costs['labels'])
        good=[i for i in range(costs['n'])if i not in costs['failed']]
        assert good
        prices=dict(n=len(good),draws=costs['n'],fingerprint=sha(raw(costs['labels'])),
            first_ticket=sha(raw([v for v in costs['labels']if v[0]==0])))
        for j,c in enumerate(menu):
            for i in good:
                for t in [0,1]:assert indexed[i,j,t]>=c['prepaid']
        for t,a in enumerate(('G1','Tree')):prices[a]=[fmean(indexed[i,j,t]for i in good)for j in range(m)]
        out['repayment']=prices
    nodeview.validate(out)
    return out
def stream(src,dst,all_bills=True):
    p=envelope(dst);manifest=get(dst+'/prices.json')
    for x,digest0 in manifest['samples'].items():
        f=OUT/f'{src}/samples/{x}.gz'
        assert pin(f)==digest0
        r=get(f)
        for q,key in zip(r['records'],r['key'],strict=True):
            assert q['id']==key['id']
            if not all_bills and q['evidence']['menu']and not(OUT/f'{dst}/bill/{key["id"]}.gz').exists():continue
            yield pack(q,p,dst),key
def lines(it):return b''.join(raw(row)+b'\n'for row in it)
def check(src='fruit',dst='taste'):
    first={}
    for q,k in stream(src,dst,False):first.setdefault(q['evidence']['stratum'],q)
    print(list(first))
    assert len(first)>1
    save(dst+'/read-first.jsonl.gz',lines(first.values()))
    print(nodeview.inspect_file(OUT/dst/'read-first.jsonl.gz',executable(READER),G1,'first'))
def data_rows(info,side):
    fields=[]
    for q,key in info:
        e=q['evidence'];m=e['menu']
        if not m:continue
        y=q['repayment'][side];t=e['first'];u=e['choice']
        better=y[t]-y[u]
        ef=lambda j:abs(m[j]['price0']-y[j])-abs(m[j]['price']-y[j])
        pairs=[(i,j)for j in range(len(m))for i in range(j)]
        sep=lambda i,j,k:abs((m[i][k]-m[j][k])-(y[i]-y[j]))
        def order(k):
            den=[(i,j)for i,j in pairs if y[i]!=y[j]]
            return fmean(.5 if m[i][k]==m[j][k] else float((m[i][k]-m[j][k])*(y[i]-y[j])>0)for i,j in den) if den else ''
        fields.append(dict(id=q['id'],room=key['room'],donor=key['donor'],rank=key['rank'],tail=side,role=e['stratum'],
             offered=len(m),n=q['repayment']['n'],shallow=t,final=u,action_changed=int(t!=u),benefit=better,
             initial_price=e['initial'],revised_price=e['value'],paid_initial=y[t],paid_final=y[u],
             same_choice_mae0=abs(m[u]['price0']-y[u]),same_choice_mae=abs(m[u]['price']-y[u]),
             mae0=fmean(abs(f['price0']-cost)for f,cost in zip(m,y)),
             mae=fmean(abs(f['price']-cost)for f,cost in zip(m,y)),
             delta_mae=fmean(ef(i)for i in range(len(y))),
             gap0=fmean(sep(i,j,'price0')for i,j in pairs),gap=fmean(sep(i,j,'price')for i,j in pairs),
             order0=order('price0'),order=order('price'),bias0=e['initial']-y[t],bias=e['value']-y[u],
             changed_quote=int(m[u]['source']=='tree'),menu_hot=sum(f['source']=='tree'for f in m)))
    return fields
def bundle(src='fruit',dst='taste',title='NODES'):
    info=list(stream(src,dst));paths=[q for q,k in info]
    documents=lines(paths);h=save(dst+'/public.jsonl.gz',documents)
    keys=save(dst+'/keys.jsonl.gz',lines(k for q,k in info))
    short={}
    for q in paths:short.setdefault(q['evidence']['stratum'],q)
    light=lines(short.values());example=save(DOC/(title+'.jsonl'),light)
    test=nodeview.inspect_file(OUT/dst/'public.jsonl.gz')
    small=nodeview.inspect_file(DOC/(title+'.jsonl'),executable(READER),G1,'all')
    assert len(short)==len(test)
    print(h,len(documents),test,small)
    save(dst+'/sample.json',dict(records=h,side=keys,example=example,counts=test,reread=small))
    records=[];summary=[]
    for tail in ['G1','Tree']:
        arr=data_rows(info,tail);records.extend(arr)
        for label in ['ALL','extended','changed','active_normal','active_weak',*list(short)]:
            if label=='ALL':z=arr
            elif label=='extended':z=[q for q in arr if q['menu_hot']]
            elif label=='changed':z=[q for q in arr if q['action_changed']]
            elif label.startswith('active'):z=[q for q in arr if q['menu_hot']and q['room'].lower()==label[7:]]
            else:z=[q for q in arr if q['role']==label]
            if not z:continue
            def grouped(k):
                d=defaultdict(list)
                for q in z:
                    if q[k]!='':d[q['donor']].append(q[k])
                return {a:fmean(b)for a,b in d.items()}
            line=dict(group=label,tail=tail,menus=len(z),actions=sum(q['offered']for q in z),changed=sum(q['action_changed']for q in z),
                 valid=sum(q['n']for q in z),**boot(grouped('benefit')))
            for key in list(arr[0])[13:]:
                groups=grouped(key);line[key]=fmean(groups.values()) if groups else ''
            line['order_donors']=len(grouped('order'))
            summary.append(line)
            if label in ['ALL','extended','changed']:print(label,tail,[round(line[k],4)for k in ['menus','changed','gain','ci025','ci975','mae0','mae','gap0','gap']])
    table(title+'-PRICES.csv',records);table(title+'.csv',summary)
if __name__=='__main__':globals()[sys.argv[1]](*sys.argv[2:])
