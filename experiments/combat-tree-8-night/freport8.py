"""Read all conditional continuations without reusing any pilot futures."""
from pairs8 import *
from post8 import report as publish,receipt as save,score_manifest,check_light
def reprices(label):
    base='reprices/'+label
    plan=get(base+'/plan.json');n=plan['depth'];seen=set()
    case=[];pool=defaultdict(list);samples=[];fail=[];status=[]
    for i,r in enumerate(plan['rows']):
        rows=[]
        for j in range(0,n,8):
            path=f'{base}/f{i:03}/b{j:03}.gz'
            if (OUT/path).exists():rows.extend(get(path))
        status.append(dict(i=i,pick=r['pick'],cell=r['cell'],donor=r['donor'],enc=r['enc'],planned=n,received=len(rows),
            state='FULL'if len(rows)==n else'partial'if rows else'unresolved'))
        if len(rows)!=n:assert label=='targeted'and len(rows)<n
        for j,item in enumerate(rows):
            assert item['salt']==int(sha(raw(['TREE-8 confirmation',label,i,j]))[:16],16)
            assert item['salt']not in seen
            seen.add(item['salt'])
            for a,v in item['out'].items():
                if 'error'in v:fail.append([i,j,a,v['error']]);continue
                assert v['win']==(v['hp']>0)and v['paid']>=0
                route=r['menus'][r['i'if a=='U'else'j']]
                assert v['actions'][:len(route)]==route
        if len(rows)!=n:continue
        for a,b in [('first','U'),('E','U'),('E','first')]:
            z=[(t['out'][a],t['out'][b])for t in rows if not('error'in t['out'][a]or 'error'in t['out'][b])]
            pairs=[(int(x['win'])-int(y['win']),x['hp']-y['hp'],x['paid']-y['paid'] if x['win']and y['win']else math.nan,x['drink']-y['drink'])for x,y in z]
            obs=list(enumerate(pairs))
            q=flat(['wins','hp','paid_both','drink'],ci(obs,seed=131071+i,count=2999))
            analytic=[mean(h for h in col if math.isfinite(h))if any(math.isfinite(h)for h in col)else math.nan for col in zip(*pairs)]
            desc=dict(row=i,pick=r['pick'],donor=r['donor'],cell=r['cell'],enc=r['enc'],step=r['step'],turn=r['turn'],life=r['hp'],
                left=a,right=b,actual_hp=r['change'],actual_win=int(r['won'][1])-int(r['won'][0]),n=len(pairs),
                rescue=sum(t[0]>0 for t in pairs),lost=sum(t[0]<0 for t in pairs),more=sum(t[1]>0 for t in pairs),less=sum(t[1]<0 for t in pairs))
            case.append(desc|q)
            if r['pick']=='hash':pool[a,b].append((r['donor'],analytic))
        for k,t in enumerate(rows):
            samples.append(dict(row=i,k=k,**{a+'_'+key:v.get(key,'')for a,v in t['out'].items()for key in ('win','hp','paid','drink','discard')}))
    out=[]
    for (a,b),q in pool.items():
        out.append(dict(left=a,right=b,**flat(['wins','hp','paid_both','drink'],ci(q,count=9999))))
    if label=='targeted':
        publish('TARGETED_STATUS.csv',status)
        assert len(status)==68 and sum(r['received']for r in status)==8*get('post/stop.json')['durable_blocks']
    return case,out,samples,fail
def source(label,pub):
    case,out,samples,fail=reprices(label)
    assert not fail
    for x in out:print([x[k]for k in ('left','right','hp_n','hp','hp_lo','hp_hi','wins','wins_lo','wins_hi','paid_both','drink')])
    for x in case:
        if x['pick']!='hash'and x['right']=='U':print(x['row'],x['enc'],x['left'],x['actual_hp'],x['rescue'],x['lost'],x['hp'])
    if pub:
        publish(pub+'_CASES.csv',case);publish(pub+'_BY_DONOR.csv',out)
        save('reprices/'+label+'/compact.gz',csvbytes(samples))
if __name__=='__main__':source(sys.argv[1],sys.argv[2]if len(sys.argv)>2 else'')
