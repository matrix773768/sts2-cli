"""Retrospective link between the first different live commitment and the fixed b7 panel."""
from sumss import *
from fixedss import sample
import csv
def run():
    by={(v['id'],v['idx']):v for v in sample('held')}
    panel=list(csv.DictReader((DOC/'HC_DETAIL.csv').read_text('utf8').splitlines()))
    scores={v['key']:v for v in panel if v['a']=='hf@2@2'and v['b']=='hf@12@2'}
    assert len(scores)==120
    out=[]
    for name in sorted(set(k[0]for k in by)):
        h=get(f'native/held/{name}.gz')
        a,b=[h['runs'][m]['result']for m in ('same','sibling')]
        t1,t2=a['tape'],b['tape']
        data=dict(id=name,cell=h['r']['cell'],donor=h['r']['donor'],changed=int(t1!=t2),
             winner=int(b['won'])-int(a['won']),hp=b['settled']-a['settled'],paid=b['paid']-a['paid'])
        at=idx=0
        while at<len(t1) and at<len(t2):
            s,r=a['rows'][at]['s'],b['rows'][at]['s']
            assert s and r
            assert [p[0]for p in s['menu']]==[p[0]for p in r['menu']]
            left=s['menu'][s['j']][0];right=r['menu'][r['j']][0]
            assert left and right and t1[at:at+len(left)]==left and t2[at:at+len(right)]==right
            if left!=right:
                key=''
                p=by.get((name,idx))
                if p and p['at']==at:
                    base=get(f'base/{name}.gz')['result']
                    if t1[:at]==base['tape'][:at]==t2[:at]:
                        key=p['key']
                        rec=scores[key]
                        assert [int(rec['first']),int(rec['other'])]==[s['j'],r['j']]
                        data.update(du=float(rec['du']),se=float(rec['se']),book=float(rec['book']))
                first=min((i for i,(x,y)in enumerate(zip(t1,t2))if x!=y),default=min(len(t1),len(t2)))
                data.update(bucket=('opening'if at==0 else 'middle')if key else 'other',key=key,
                         action=at,index=idx,firstMoveDiff=first if t1!=t2 else None,commonFirst=int(left[0]==right[0]),
                         old=s['j'],new=r['j'],path0=' '.join(map(str,left)),path1=' '.join(map(str,right)))
                break
            at+=len(left);idx+=1
        else:
            assert t1==t2 and data['hp']==data['paid']==data['winner']==0
            data['bucket']='identical'
        out.append(data)
    assert len(out)==260 and sum(v['changed']for v in out)==160
    assert sum(v['hp']for v in out)==43 and sum(v['winner']for v in out)==3
    assert len({v['key']for v in out if v.get('key')})==sum('du'in v for v in out)
    output('FIRST_COMMIT',out)
    for (bucket,),items in groups(out,'bucket'):
        print(bucket,len(items),sum(v['changed']for v in items),sum(v['hp']for v in items),
              sum(v['winner']>0 for v in items),sum(v['winner']<0 for v in items),
              sum(v.get('commonFirst',0)for v in items),sum(v.get('du',0.)for v in items))
    for v in out:
        if v['winner']:print(v['id'],v['index'],v['bucket'],v['hp'],v.get('du'))
if __name__=='__main__':run()
