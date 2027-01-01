"""DEV mechanisms and transfer. No changes to the signed cohorts."""
from runtime12 import *
from native12 import battle,Probe,moves
from law12 import enumerate_answers,action,valid
from questions12 import Q,queries
from measures12 import code
import copy
def detect():
    roots=read(W/'audit_only/roster.json')[5:]
    jobs=[(x,battle(x['id']))for x in roots]
    init(['E12','B12']);out=[]
    with closing(connect())as h:
        for r,b in jobs:
            for arm in ['Plan','B12','E12']:
                y=play(h,b,arm,dict(audit_force=r['prefix']))
                p=y['world']['search_log'][0]
                assert p['step']==len(r['prefix'])
                out.append([r['tag'],arm,p,y['world']['tape'],y.get('updates',[])])
        assert not h.identity()['denied']
    save(W/'audit_only/stock.gz',out)
@net.torch.inference_mode()
def report():
    data=read(W/'audit_only/stock.gz')
    pv=read(W/'review/counter.gz')[5:];results=[]
    m=ev.load()
    with closing(Probe())as probe:
        for table in pv:
            t=table['x'];k=t['id'];root=t['tag'];r=read(W/f'pairs/dev/{root}.gz')
            lookup={a:(s,t0,history)for z,a,s,t0,history in data if z==root}
            deck=battle(k)['public']['deck'];ctx=net.static(deck)
            engine=Revised(m);engine.trials={x['state']:x['sim']for x in lookup['E12'][2]if x['sim']}
            obs={}
            for arm,(s,w,hist)in lookup.items():
                f=s['f6'];z=f['result7']
                obs[arm]=dict(menu=f['offer']['words'],pick=f['pick'],reason=z.get('reason'),focus=z.get('focus'),commit=f['commit'],values=z.get('values'),
                              c1=z['steps'][0]['values']if z['steps']else [])
                assert w[s['step']:s['step']+len(f['commit'])]==f['commit']
            pair=[]
            for i,a0 in enumerate(t['words']):
                run=probe(k,t['prefix']+a0,trace=True)
                y=run['trail'][len(t['prefix']):];info=[]
                for x in y:
                    b=x['b'];spell=x['m'][x['a']]
                    info.append([spell,action(b,spell),b['energy'],b['block']])
                p=r['z'][i]['c'];q=queries(p)
                x=net.run(m,[p],ctx);cut=net.run(m,[p],ctx,cut=True)
                swapped=net.run(m,[p],ctx,override=x['f'].roll(1,1))
                rate=engine.prices([p],deck,1)[0]
                outcomes=[]
                for side in r['z'][2+i::2]:
                    if not side['arrived']:outcomes.append(None);continue
                    n=side['nodes']
                    requests=[q[j]._replace(depth=2)for j in [0,3,5,7,11,12,13,14,16,18]]
                    paths=enumerate_answers(n,requests)
                    outcomes.append([None if not z else [min(z.values())if req.op=='minPaid' else max(z.values()),moves(n,next(iter(z)))]for z,req in zip(paths,requests)])
                key=code(p)
                pair.append(dict(actions=info,c=p,q=list(map(list,q)),public=key,inventory=ctx,
                   pred=x['f'][0].tolist(),windows=x['z'][0].tolist(),mu=float(x['mu'][0,0])*80,
                   cut=float(cut['mu'][0,0])*80,wrong=float(swapped['mu'][0,0])*80,
                   after=rate,usage=next(z for z in engine.history if z['state']==key),
                   endogenous=any(u['state']==key for u in lookup['E12'][2]),truth=outcomes))
            results.append(dict(root=root,methods=obs,pair=pair,quotes=table['means']))
            print(root[:7],[[t[1]for t in p['actions']] for p in pair],[(round(p['mu'],2),round(p['after'],2),p['endogenous'])for p in pair],
                  [(k,t['pick'],t['reason'],t['commit'])for k,t in obs.items()])
    save(W/'review/stock.gz',results)
def cost():
    """Supplement matching attacks with unequal energy cost and unchanged legal defenses."""
    import source11 as src
    src.h.setup();m=ev.load()
    rows=[];seen=set()
    with closing(src.h.port.Paired())as obs,closing(Probe())as pr,net.torch.inference_mode():
        for f in sorted((W/'natural/dev').glob('*')):
            k=f.stem;v=read(f);deck=battle(k)['public']['deck'];ctx=net.static(deck)
            for r in v['records']:
                if r['trunc']:continue
                n=r['nodes']
                for j,y in enumerate(n):
                    if not y.get('b') or y['b']['choice'] or not any(c['block']>0 for c in y['b']['hand']):continue
                    if j and y['p']!=0:continue
                    cand=[]
                    for z in n:
                        if z.get('p')!=j or 'b'not in z or z['b']['choice']:continue
                        op=y['m'][z['a']];a0=action(y['b'],op)
                        if not a0:continue
                        card=y['b']['hand'][int(op.split('hand_idx: ')[1].split(',')[0])]
                        if card['card_type']=='Attack'and len(z['b']['enemies'])and valid(z['b']['enemies'][0]):cand.append((z,card))
                    opts=[(hi,lo)for hi,hc in cand for lo,lc in cand if hi['b']['energy']<lo['b']['energy'] and
                        (lc['cost']==0 or lc['cost']!=lc['base_cost']or hc['cost']!=hc['base_cost'])]
                    if not opts:continue
                    root=sig(y['b'])
                    if root in seen:continue
                    hi,lo=opts[0];pre=v['tape'][:r['start']]+moves(n,j)
                    questions=[Q(1,'joint',0,0,5,t,depth=2)for t in (0,1,2)]
                    vals=[]
                    for alt in [hi,lo]:
                        z=pr(k,pre+[alt['a']],2,1024)
                        if z['unresolved']:break
                        vals.append([int(bool(e))for e in enumerate_answers(z['nodes'],questions)])
                    if len(vals)<2 or vals[0]==vals[1]:continue
                    slot=next(i for i in range(3)if vals[0][i]!=vals[1][i])
                    q=questions[slot];seen.add(root)
                    for z in [hi,lo]:
                        c=obs(**src.h.pv.hdr(battle(k)),actions=pre+[z['a']],init=True)
                        assert c[-1]['board']==z['b']
                    b0=[hi['b'],lo['b']];out=net.run(m,b0,ctx,[[q],[q]])
                    cut=net.run(m,b0,ctx,[[q],[q]],cut=True)
                    rows.append([k,pre,[hi['a'],lo['a']],list(q),[x[slot]for x in vals],out['f'][:,0,0].tolist(),cut['f'][:,0,0].tolist(),out['mu'][:,0].tolist()])
                    if len(rows)>=20:break
                if len(rows)>=20:break
            if len(rows)>=20:break
    print('matched',len(rows))
    save(W/'review/cost_pairs.gz',rows)
if __name__=='__main__':globals()[sys.argv[1]]()
