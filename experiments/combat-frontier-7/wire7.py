"""Paired unpack-vs-raw trial. Never exclude unsuccessful calls from host clocks."""
from play7 import *
from collections import Counter
def normalize(sample):
    w=sample['result']['world'];counts=Counter()
    rows=[]
    for l in w['search_log']:
        f=l['f6']
        if 'network7'in f:
            for a,b in f['network7']:
                counts.update(native=a[-1],roundtrip=b)
        result=f.get('result7',{})
        for step in result.get('steps',[]):
            pack=step['job'].pop('pack7',False)
            if pack:
                n,m=step.pop('transport')
                assert n==step['cCount'] and n>=m
                counts.update(board=n,unique=m)
        rows.append((l['step'],f.get('offer',{}).get('words'),f['commit'],l.get('scores'),result))
    return counts,[w['tape'],w['settled'],rows]
def run(name,tag,group,variants):
    cases=panel(group);choices=variants.split(',')
    names=[p+'_'+y for y in choices for p in ('Raw','Pack')]
    params={m:version(m)for m in names}
    table=[]
    pulse('beginwire',True)
    with closing(launch(tag))as e:
        for i,(r,b)in enumerate(cases):
            for j,style in enumerate(choices):
                seen=None
                for mode in [p+'_'+style for p in (('Raw','Pack')if (i+j)%2==0 else ('Pack','Raw'))]:
                    cfg=params[mode]
                    x=e.run(b,cfg)
                    y=dict(case=r,b=b,result=x,mode=mode,cfg=e.opts,offline=None)
                    dest=W/name/mode/(r['id']+'.gz')
                    log(dest,y)
                    count,val=normalize(y)
                    if seen is not None:assert seen==val,(mode,r['id'],compare.delta(seen,val))
                    else:seen=val
                    table.append(dict(id=r['id'],arm=style,flag=mode.split('_')[0],seconds=x['wall'],
                        unique=count['unique'],total=count['board'],whole=count['native']+count['roundtrip'],native=count['native']))
            if i%10==0:pulse('wire');print(i,flush=True)
        log(H/'jobs'/(name+'.json'),dict(done=pulse('wired'),cases=len(cases),roster=names,items=table,tag=tag,identity=e.identity()))
def summary(name):
    data=get(H/'jobs'/(name+'.json'))
    res=defaultdict(Counter)
    for r in data['items']:
        arm=(r['arm'],r['flag'])
        res[arm].update({k:r[k]for k in ('seconds','unique','total','whole','native')})
    table(name,[dict(mode=a[0],type=a[1],n=data['cases'],**totals)for a,totals in res.items()])
    for a,x in res.items():print(a,x)
if __name__=='__main__':
    if sys.argv[1]=='summary':summary(sys.argv[2])
    else:run(*sys.argv[1:])
