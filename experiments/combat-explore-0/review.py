"""Read-only cold review. No worker, rollouts, checkpoint writes or changes to sealed files."""
from explore import *
import rp_verify as v
from statistics import mean
def check():
    physical()
    proof=read(OUT/'recomputed.json')
    assert proof['source']==sha(CE/'rp_verify.py')
    assert proof['paired']==v.paired()
    print('paired',proof['paired']['keys'],flush=True)
    pop=v.rows('population')
    total=Counter();cards=Counter();hist=Counter();live=Counter();members=set()
    for ref in read(Z/'train/events.json')['refs']:
        t,c,j=v.history(ref);total.update(t);cards.update(c);members.update(j)
    assert dict(total)==proof['history'] and len(members)==63096
    for ref in read(Z/'main/routes.json')['refs']:
        t,c,j=v.panel(ref);hist.update(t);live.update(c)
    assert all(hist[k]==x for k,x in proof['main'].items())
    for q in v.rows('coverage'):
        if q['type']!='Power' or q['room']!='*':continue
        n=q['policy'];k=q['id']
        for col in ('legal','manual','post_C'):
            assert int(q[col])==(cards[k,col] if n=='train' else live[n,k,col])
    print('reproduced',len(members),hist['full'],flush=True)
def replay(ident,stage):
    assert stage in ('main','extra','confirm')
    lock=read(Z/stage/'allocation.json')
    r,=[r for r in lock['roots'] if r['id']==ident]
    ref=read(Z/stage/'forks.json')['refs'][lock['roots'].index(r)]
    x=v.load(ref);assert x['r']==r and x['certified']
    log=v.load(r['trace']);view=log['rows'][W][r['step']]
    print(ident,stage,x['root']['job']['enc'],r['turn'],r['hp'],r['card'],r['window'])
    print('hand',view['hand'],'energy',view['energy'],'powers',view['power'])
    print('top',r['top'],'quote',r['quote'],'deployed',r['deploy'],'alternative',r['alt'],'model gap',r['delta_hat'])
    deltas=[]
    for i,b in enumerate(x['results']):
        values=[]
        for role in ('current','alternative'):
            a=b['runs'][role];assert a['verified'] and a['key']==b['key']
            f=a['settlement'];m=len(r[role]);assert [q[1] for q in f['actions'][:m]]==r[role]
            if i==0:print(role,r[role],view['paths'][r['deploy' if role=='current' else 'alt']] if r['window']=='menu' else view['menu'][r[role][0]])
            values.append(f['hp'] if f['win'] else 0)
        deltas.append(values[1]-values[0]);print('key index',i,values,'delta',deltas[-1])
    print('mean',mean(deltas))
if __name__=='__main__':
    if sys.argv[1:]==['--all']:check()
    else:replay(*sys.argv[1:])
