"""No selection change. Re-price the most costly fixed native discrepancies and
the first four duplicated inputs per act under fresh paired conditions."""
from env5 import *
import native5
from statistics import fmean
def run():
    jobs={}
    for r in tab('WORST.csv'):
        if int(r['act'])and r['model']=='M':
            jobs[r['split'],int(r['pos']),int(r['j'])]='worst'
    alias=defaultdict(list)
    for r in tab('ALIAS.csv'):
        if int(r['act']):
            key=r['split'],int(r['pos']),int(r['j'])
            alias[key].append([int(r['u']),int(r['v'])])
    for act in [1,2,3]:
        avail=[k for k in alias if get(f'{k[0]}/reveal/{k[1]}.gz')['request']['points'][k[2]]['act']==act]
        for k in avail[:4]:jobs.setdefault(k,'alias')
    # Also replay every genuinely new binary combination, as specified before prices.
    for r in get('quotes/summary.gz')['rows']:
        if r['act'] and (r['pair']or r['triple']):jobs.setdefault((r['split'],r['pos'],r['j']),'novel')
    summaries=[];proofs=[];c=Counter();p=native5.start('live1')
    for (role,i,j),why in jobs.items():
        req=get(f'{role}/reveal/{i}.gz')
        old=req['response']['rows'][j];pt=req['request']['points'][j]
        tickets=[number('cold64',i,j,t) for t in range(64)]
        assert not set(tickets)&set(pt['tickets'])
        request=dict(req['request'],points=[dict(pt,tickets=tickets)],actions=req['request']['actions'][:pt['off']])
        v=native5.ask(p,request)['rows'][0]
        raw0=get('data/native-'+role+'/x.gz')['meta'];off=0
        for r in raw0:
            if r[2]==i and r[3]==j:break
            off+=len(r[-1])
        else:raise AssertionError()
        t=get('quotes/native-'+role+'.gz')['pred']
        assert v['actual']==old['actual']
        new=v['rows']
        for u,w in alias.get((role,i,j),[]):
            c['equal']+=1;c['different']+=int(new[u]['y']!=new[w]['y'])
            c['different_target']+=int([q[:2]for q in new[u]['y']]!=[q[:2]for q in new[w]['y']])
        for k,(a,b)in enumerate(zip(new,old['rows'],strict=True)):
            c['matched']+=1
            assert all(a[key]==b[key]for key in a if key!='y')
            row=dict(role=role,i=i,j=j,act=pt['act'],room=pt['room'],enc=pt['enc'],reason=why,index=k,
                first=old['actual']['menu'][a['path'][0]],c=a['c'],kind=a['kind'],source=a['source'],
                old_loss=fmean(q[0]for q in b['y']),old_dead=sum(q[1]for q in b['y']),
                new_loss=fmean(q[0]for q in a['y']),new_dead=sum(q[1]for q in a['y']))
            for arm in 'MmBb':
                y,d=t[arm][off+k];d+=int(a['kind']=='dead')
                row.update({arm:round(y+128*d+a['c'],6),arm+'_risk':round(d,6)})
            summaries.append(row)
        v.pop('ns');proofs.append(dict(req=request,v=v))
    assert native5.close(p)==0
    print(c,len(jobs))
    table('WITNESSES.csv',summaries);save('cold64.gz',dict(rechecked=c,cases=proofs))
if __name__=='__main__':run()
