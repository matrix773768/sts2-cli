"""Complete trajectories from eligible DEV episodes, all attempts and failures counted."""
from pulse_run import *
def events(u):
    return [x[4]['resource']for x in u['log']if 'resource'in x[4]]
def metrics(label,arms,people):
    out=[];summary=[]
    for m in arms:
        for j,r in enumerate(people):
            record=data(f'{label}/{m}-{j}.gz')
            assert record['r']==r
            q=record['result']
            t=old('anchor/T',r)
            v=validate(q,t)
            probes=record.get('probes',[])
            z=events(q)
            n=lambda k:sum(e['status']==k for e in z)
            row=dict(j=j,method=m,cell=r['cell'],won=int(q['won']),settled=q['settled'],drink=q['drink'],
                delta=q['settled']-t['settled'],net=int(q['won'])-int(t['won']),extra=q['drink']-t['drink'],
                changed=int(bool(v)),actions=len(v),first=v[0][0]if v else '',n=len(z),
                test=n('test')+n('changed'),broken=sum(e['status'].endswith('gap') for e in z),
                survey=n('survey_gap'),hands=n('column_gap'),pilot=n('pilot_gap'),bound=n('closure_gap'),
                fallback=n('test_gap'),visits=sum(e.get('steps',0)for e in z),
                probes=sum(len(p['paths'])for p in probes),
                extended=sum(a[3]>0 for e in z for a in e.get('guard7',{}).get('evidence',[])),
                restored=sum(a[3]for e in z for a in e.get('guard7',{}).get('evidence',[])),
                skipped=sum(len(e.get('guard7',{}).get('skip',[]))for e in z),
                ms=q['whole']/1.e6,cpu=(q['cpu']+record.get('worker_cpu',0))/1.e6)
            out.append(row)
        y=[x for x in out if x['method']==m]
        item=dict(method=m,battles=len(y),worst=min(x['delta']for x in y),best=max(x['delta']for x in y))
        for k in y[0]:
            if k not in ('j','method','first','cell'):item[k]=sum(x[k]for x in y)
        print(m,*(round(item[k],3)for k in ('won','delta','changed','actions','n','test','broken','probes','extended','restored','skipped','ms','worst','best')))
        summary.append(item)
    save(DOC/(label.upper()+'-PLAY.csv'),out)
    save(DOC/(label.upper()+'-TOTAL.csv'),summary)
if __name__=='__main__':metrics(sys.argv[1],sys.argv[2].split(','),dev())
