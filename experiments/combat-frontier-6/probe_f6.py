"""Isolated replay. Never imported by ordinary play."""
from host_f6 import *
base=policy.menu
def menu(q,cfg):
    a=base(q,cfg)
    if q['step']==at:
        for word in extra:
            if word in a['words']:continue
            a['words'].append(word);a['kinds'].append('test');a['witness'].append(None)
    return a
def jobs():
    for id,j,kind in [('w1481Normal',0,'draw'),('w0971Boss',7,'potion'),('w0971Boss',8,'choice'),
                      ('w0861Elite',12,'phase'),('w1481Elite',2,'top'),('w1902Weak',5,'act')]:
        z=get(W/f'tune/C/{id}.gz')
        for key in [None,743219,2983407]:
            force=dict(audit_force=z['result']['world']['tape'][:j])
            if key!=None:force.update(resalt_at=j,resalt_key=key)
            yield kind+'-'+str(key),z['case'],z['b'],force,[]
    for id,j in [('w0912Boss',12),('w1412Boss',29),('w1401Boss',7),('w1401Boss',13)]:
        z=get(ROOT/f'survey/c/{id}.gz')
        paths=sorted((ROOT/'counter').glob(f'{id}-{j}-*'))
        word=[f['index']for f in get(paths[0])[1:]]
        yield id+'-'+str(j),z['case'],z['b'],dict(audit_force=z['result']['world']['tape'][:j]),[word]
    for id,j in [('w0642Elite',2),('w1721Boss',0)]:
        from joint_f6 import spec
        z=get(W/f'tune/C/{id}.gz')
        yield id,z['case'],z['b'],dict(audit_force=z['result']['world']['tape'][:j]),spec(id)[1][j]
def run(tag,name):
    global at,extra
    tasks=list(jobs())
    policy.menu=menu
    with closing(Engine(tag))as e:
        for task,r,b,force,extra in tasks:
            at=len(force['audit_force'])
            print(task,do(e,r,b,'Q',dict(mode=2,audit=True,detail=True,fixed=bool(extra)),W/name/(task+'.gz'),force),flush=True)
        record(HOST/(name+'.json'),e.identity())
if __name__=='__main__':run(*sys.argv[1:])
