"""Compare compact transition search with the standard transition on every sampled action."""
from play7 import *
def twin(label,binary,group,mode,stop='0'):
    inputs=panel(group)
    cfg=version(mode)
    if int(stop):inputs=inputs[:int(stop)]
    pulse('twin'+label,True)
    with closing(launch(binary))as e:
        stats=Counter()
        for r,b in inputs:
            id=r['id'];out=[]
            for full in (True,False):
                c=dict(cfg,full=full,trace=1)
                x=e.run(b,c)
                w=x['world'];logs=[]
                for l in w['search_log']:
                    u=l['f6'];d=u.get('result7')
                    if d:
                        for s in d['steps']:
                            assert s['job'].pop('full')==full
                            if not full:
                                stats.update(actions=s['n'],trials=sum(map(len,s['evidence'])),leaves=s['cCount'])
                    logs.append([l['step'],u['commit'],d])
                out.append([logs,w['settled'],w['tape']])
            log(W/label/(id+'.gz'),dict(id=id,ref=out[0],test=out[1]if out[1]!=out[0]else sig(out[1])))
            assert out[0]==out[1],(id,compare.delta(*out))
            stats.update(fights=1,roots=len(logs))
            print(id,stats['actions'],flush=True)
        log(H/'jobs'/(label+'.json'),dict(completed=pulse('endtwin'+label),stats=stats,mode=mode,cfg=cfg,identity=e.identity()))
        print(stats)
if __name__=='__main__':twin(*sys.argv[1:])
