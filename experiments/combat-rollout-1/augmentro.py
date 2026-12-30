"""Secondary diagnostic. Select by vote differences only, never by b7 outcomes."""
from judge import block
from tablesro import *
def subset():
    v=get('judge/dev/book.json')
    rows=[]
    for e in v['rows']:
        votes={}
        for label in ('dev','match'):
            x=get('pair/'+label+'/'+e['r']['key']+'.gz')
            votes[label]=[int(sum(util(b[0])-util(a[0])for a,b in t['runs'])>0) for t in x['samples']]
        if any(len(set(t))>1 for t in votes.values()):rows.append(dict(e,votes=votes))
    for i,e in enumerate(rows):e['serial']=(0xdf<<56)+(1906<<44)+(i<<28)
    info('disputes',len(rows),save('judge/dispute/book.json',dict(at=now(),domain=1906,rows=rows)))
def analysis(n):
    fresh=judge('dispute',n)
    v=get('judge/dispute/book.json')
    full=[]
    for label in ('dev','match'):
        for r in roots('dev'):
            e=next((a for a in v['rows'] if a['r']['key']==r['key']),None)
            gap=0.
            if e:
                votes=e['votes'][label]
                b=fresh[r['key']]
                gap=mean(rawdiff(b[e['ids'][0]],b[e['ids'][1]]))
            else:votes=[0]*4
            for method,index in [('F',1),('G',2),('oneG',3)]:
                full.append(dict(label=label,key=r['key'],donor=r['donor'],method=method,
                          delta=fmt((votes[index]-votes[0])*gap),diff=int(votes[index]!=votes[0])))
    return full
if __name__=='__main__':
    if sys.argv[1]=='part':block('dispute',0,*sys.argv[2:])
    elif sys.argv[1]=='run':
        if not (OUT/'judge/dispute/book.json').exists():subset()
        lanes(3,'part',sys.argv[2])
