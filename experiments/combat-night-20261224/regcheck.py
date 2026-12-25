"""Check exact cost-preserving search accelerator controls on identical root inputs."""
from nbase import *
def check(tag):
    path=T/'roots'/tag
    receipts=read(path/'done.gz');spec=read(path/'lock.json')
    assert fh(path/'lock.json')==receipts['lock']
    pairs=[(a,b)for a,b in [('P','N192m7'),('W','N2816m7')]if b in spec['order']];assert pairs
    totals={a:Counter()for a,b in pairs};times={a:Counter()for a,b in pairs}
    for i in range(len(receipts['files'])):
        f=path/'items'/f'{i//128:04d}'/f'{i}.gz';assert fh(f)==receipts['files'][str(i)][0]
        d=read(f)['data']
        for a,b in pairs:
            if not d:continue
            p,q=d[a],d[b]
            for key in ('position','outcomes','lead','chosen','idx','alternative','tie','ref','replaced','reveals','stats','witness'):
                if key=='outcomes':
                    assert [row[:6]for row in p[key]]==[row[:6]for row in q[key]],(i,key,a)
                else:assert p.get(key)==q.get(key),(i,key,a)
            for key in ('b','c','calls','crows','lanes','licenses','more'):
                assert p['bill'][key]==q['bill'][key],(i,key)
            cost=p['bill'];new=q['bill']
            totals[a].update(dict(n=1,steps=p['stats']['steps'],end=len(p['outcomes']),ct=p['stats']['duplicates'],
                         same=p['stats']['uncertain_kept'],probes=p['stats']['attempts']))
            times[a].update({k:bill[k] for bill in [cost]for k in ('strategy','genwall','proposal','cycles','wall')})
            times[a].update({'new_'+k:new[k] for k in ('strategy','genwall','proposal','cycles','wall')})
            if q.get('lookup'):
                rows,test,states,size=q['lookup']
                assert rows==len(p['outcomes'])+p['stats']['duplicates']
                totals[a].update(dict(compared=test,rows=rows,states=states,buckets=size))
    for k,x in times.items():print(k,totals[k],{t:round(x['new_'+t]/v,4)for t,v in x.items()if not t.startswith('new_')and v})
    put(path/'parity.json',dict(totals=totals,profiling=times,code=fh(Path(__file__)),manifest=fh(path/'done.gz')))
if __name__=='__main__':check(sys.argv[1])
