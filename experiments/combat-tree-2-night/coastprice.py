"""Compare complete native prefix menus. Keep failures in the old ledgers."""
from pricecheck import *
def basegames():
    for k,r,a,src,v in slices(fresh(NAT)):
        if abi(r['frame'])==BASE:yield k,r,a,src,v
    fam=fresh(AREA)
    for k in get('south/lock.json')['keys']:
        r=fam[k]
        if abi(r['frame'])!=BASE:continue
        for a in lineup(r['prefix']['room']):
            src='south'
            v=get(src+'/'+k+'-'+a+'.gz')
            if v['ok']:yield k,r,a,src,v
def check(tag='v51',dst='postcheck',label='POSTCHECK',adapter=prepare,stream=basegames):
    ready58();rows=[]
    fields=('j','word','length','fee','draw','turn','quote','exact','m','state')
    with service(tag)as h:
        for k,r,a,src,v in stream():
            path=OUT/dst/(k+'-'+a+'.gz')
            if not path.exists():
                guard()
                f=r['frame']|v['facts'];g=adapter(f)
                assert list(g.code)==v['initial']['code'] and list(g.init)==v['initial']['state']
                changes=[];counts=Counter();cfg=Setup(**v['cfg'])
                for i,c in enumerate(v['calls']):
                    q=quote2(h,v['initial'],cfg,0,v['steps'][c['index']]['s'])
                    d=decode(q)
                    diff=[key for key in fields if d[key]!=c['d'][key]]
                    if q['F']!=c['offers']:diff.append('offers')
                    if diff:
                        changes.append(dict(index=i,fields=diff,offers=q['F'],current=q['D']))
                        counts.update(diff)
                row=dict(key=k,room=r['prefix']['room'],arm=a,source=src,build=tag,at=v['build'],
                         calls=len(v['calls']),changed=len(changes),offers=counts['offers'],words=counts['word'],fees=counts['fee'],quotes=counts['quote'])
                save(path,dict(summary=row,changes=changes,tag=pin(executable(tag))))
            data=get(path);assert data['tag']==pin(executable(tag))
            row=data['summary']
            if row['changed']:print(row,flush=True)
            rows.append(row)
    print(len(rows),{x:sum(q[x]for q in rows)for x in 'calls changed offers words fees quotes'.split()})
    table(label+'.csv',rows)
if __name__=='__main__':check(*sys.argv[1:])
