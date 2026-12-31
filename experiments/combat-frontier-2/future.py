"""Conditional paired repricing. Every intervention included, no selection by sign."""
from recheck import *
from statistics import mean,stdev
def summarize(label,complete):
    spec=get('recheck/'+label+'.gz')
    counts=[]
    tickets=set()
    for j,g in enumerate(spec['cases']):
        cols=[]
        for k in range(spec['n']):
            name=f"recheck/{label}/{g['name']}-{k}.gz"
            if not (OUT/name).is_file():
                assert not complete
                continue
            record=get(name)
            env=ticket(label,g,k);r=record['runs'];at=g['at']
            assert env==record['ticket']and env not in tickets
            assert len({x['public']for x in r})==1 and sorted(record['order'])==list(range(len(r)))
            tickets.add(env)
            for p,y in enumerate(r):
                word=g['paths'][p]
                assert strip(point(y,at))==g['prior']
                assert y['tape'][:at+len(word)]==g['prefix']+word
                assert y['won']==(y['settled']>0)
            cols.append(r)
        if len(cols)<2:continue
        for m,pos in g['methods'].items():
            diff=[r[pos]['settled']-r[0]['settled']for r in cols]
            win=[int(r[pos]['won'])-int(r[0]['won'])for r in cols]
            adj=[a+46*b for a,b in zip(diff,win)]
            note=g['meta'][m]
            se=stdev(diff)/math.sqrt(len(cols))
            counts.append(dict(j=g['j'],cell=g['r']['cell'],at=at,turn=note.get('turn'),mode=m,idx=pos,n=len(cols),
                hp=mean(diff),se=se,net=sum(win),wins=sum(b>0 for b in win),losses=sum(b<0 for b in win),util=mean(adj),
                reported=note.get('outcome',[None])[0],h0=mean(v[0]['settled']for v in cols),h1=mean(v[pos]['settled']for v in cols)))
    assert not complete or len(tickets)==len(spec['cases'])*spec['n']
    if complete:
        save(W/f'{label}-future.csv',counts)
    for arm in spec['modes']:
        seq=[x for x in counts if x['mode']==arm]
        print(arm,len(seq),round(mean(x['hp']for x in seq),3),sum(x['net']for x in seq), [(x['j'],x['at'],round(x['hp'],2),x['net'])for x in seq][:12])
    return counts
if __name__=='__main__':summarize(sys.argv[1],len(sys.argv)<3)
