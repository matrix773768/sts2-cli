"""Publish inexpensive recoverable model, throughput, dose and case indexes."""
from explain3 import *
def metadata():
    cfg=valid()
    models=[]
    for a in ['G1',*STUDENTS]:
        v=read(model(a).with_name('model.json'))
        old=a=='G1'
        s={} if old else v['log'][-1]
        teacher='cheap10' if old else v['teacher']['teacher']
        rows=[r for r in tab('BENCH') if r['arm']==a]
        models.append(dict(model=a,sha=verify_weight(a),bytes=model(a).stat().st_size,
                   source=model(a).relative_to(LOG).as_posix(),teacher=teacher,
                   teacher_weight=verify_weight(teacher) if teacher!='cheap10' else '',seed=263971 if old else v['seed'],
                   checkpoint=2400 if old else v['steps'],fit_s=v.get('seconds',''),vram=v.get('vram',''),
                   matching=v.get('paired',''),batches=v.get('batches',''),normalization=v.get('norm',''),
                   replay_calls=sum(int(q['calls']) for q in rows),quote_ns=sum(int(q['ns']) for q in rows)/sum(int(q['calls']) for q in rows),
                   **s))
    table('WEIGHTS.csv',models)
    logs=[]
    for name,ops in [('scout',['bank','F2','G2']),('full',['bank','F2','G2','F3','G3a','G3b','G3c'])]:
        for arm in ops:
            r=get(f'{name}/{arm}/receipt.json')
            spec=get(f'{name}/{arm}/spec.json')
            cold=get(f'cold/{arm}.json')['summary'] if name=='full' else {}
            logs.append(dict(name=name,arm=arm,teacher=spec['teacher'],votes=spec['budget'] if arm!='bank' else 0,
              **r['counts'],seconds=r['clock']['wall']/1e9,cpu=r['clock']['cpu']/1e9,
              wall_per_k=r['per1000']['wall'],cpu_per_k=r['per1000']['cpu'],bytes=r['storage'],
              cold_votes=cold.get('votes',0),cold_cuts=cold.get('cuts',0),cold_features=cold.get('features',0)))
    table('GENERATION.csv',logs)
    s=get('sentinel.gz')
    v=[]
    for q in s['witnesses']:
        r=s['records'][q['teacher']]['W'][s['first']]
        v.append(dict(rank=s['rank'],salt=s['salt'],route=q['route'],teacher='G1' if q['teacher'] else 'mu',index=s['first'],
           state=r[0],word=r[1],length=r[2],fee=r[3],previous_paid=r[4],total=q['paid'],segments=len(q['actions'])))
    table('SENTINEL.csv',v)
    print('models',[(r['model'],round(r['quote_ns'],2)) for r in models])
def native_actions():
    from physical3 import DECODE
    actions=[]
    for i,r in enumerate(sel('physical',valid()),1):
        z=get(f'cold/native/{i}.gz')['results']
        v=get(f'native/{i}.gz')['results']
        for a in DECODE:
            q=v[a]
            actions.append(dict(rank=r['rank'],room=r['room'],enemy=r['enemy'],arm=DECODE[a],paid=q['loss'],
              turns=' '.join(map(str,q.get('turns',[]))),actions=' | '.join(z[a]['acts']),fees=' '.join(map(str,q['bills']))))
    table('ACTIONS.csv',actions)
if __name__=='__main__':
    for k in sys.argv[1:]: (metadata if k=='meta' else native_actions)()
