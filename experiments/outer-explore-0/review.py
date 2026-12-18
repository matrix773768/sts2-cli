"""Read-only playback of recorded, hash-checked public observations. No worker, game or optimizer launch."""
from rp_check import rows,audit_offers,fight_check
from rp_verify import setup,raw,ROOT
from outer import *
from concurrent.futures import ProcessPoolExecutor
from library import split
import json
EXAMPLES=[('menu','ecbee192d83aa466',201),('battle','81ac03f59e359826',None),
          ('battle','c0165a586bfa1470',None),('battle','b2ff9609dd8e76ae',None)]
def example(kind,id,step=None):
    if kind=='menu':
        reg=obj(Z/'register.json.gz')
        s,=[a for a in reg['ordered'] if anon(a)==id];i=reg['owner'][str(s)]
        chunk=fast(read(Z/ROOT)['parts'][i])
        raw=fast(chunk['source']);sc=fast(chunk['scores'])
        g,=[x for x in raw['rows'] if x['seed']==s]
        q,=[x for x in g['outside'] if x['i']==step]
        _,_,ph,vs,j=next(v for v in sc['rows'] if v[:2]==[s,step])
        assert ph[vs.index(max(vs))]==j==q['raw']
        pre=next((d for t,d in reversed(g['changes']) if t<step),g['initial'])
        return dict(kind=kind,id=id,step=step,act=q['act'],floor=q['floor'],room=q['room'],hp=q['hp'],cap=q['max'],
                    gold=q['gold'],deck=pre,menu=q['cards'],legal=q['menu'],mask=q['mask'],scores=vs,selected=q['menu'][j],after=q['after'])
    assert kind=='battle'
    key=read(Z/'chain.json')['index'][id];raw=fast(key['ref']);q=raw['active'][str(key['j'])]
    start=q['meta']['start'];entry=obj(Z/'entry/sample.json.gz')['examples'][id]
    assert start==entry['i']
    uid=anon(next(r['seed'] for r in raw['all'] if r['j']==key['j']))
    actions=[];played=[];witness=[]
    for v in q['rows']:
        allowed={b:v['hand'][ix] for b,ix in v['cards']};chosen=allowed.get(v['raw'])
        if chosen and chosen[0] in AB:played.append((v['i'],v['turn'],chosen[0]))
        if set(AB)<={x[0] for x in allowed.values()}:
            witness.append(dict(step=v['i'],turn=v['turn'],energy=v['energy'],legal={j:k for j,k in allowed.items() if k[0] in AB},chosen=chosen))
        if chosen and chosen[2]=='Attack':actions.append([v['i'],chosen[0],dict(v['power']).get('Strength',0)])
    spans=[[t+start,seq] for t,seq in q['events'] if any(e.startswith('begin:') and int(e.split(':')[4])>0 for e in seq)]
    return dict(kind=kind,id=uid,battle=id,enemy=q['meta']['enc'],start=start,relics=entry['relics'],played=played,
                concurrent=witness,windows=spans,attacks=actions,C=[i for i,_ in q['meta']['cs']])
def full():
    reg=obj(Z/'register.json.gz');pilot={r['seed']:sig(r) for p in read(Z/'pilot/tapes.json')['refs'] for r in fast(p)['rows']}
    data=read(Z/ROOT);tapes=read(Z/'main/tapes.json')['refs'];scores=read(Z/'main/scores.json')['refs']
    totals=Counter();orig=[];hard=[];acts=[];pairs=[];repetitions={};events=Counter()
    sources=read(PLAN);seeds=fast(sources['reg'])['roles']['fresh']
    assert len(seeds)==len(set(seeds))==64000
    assert sorted([s for s in seeds if split(s)=='train'],key=rank)==reg['ordered']
    ledgers=[read(open_pin(ref)) for ref in reg['waves']]
    issued=[f for w in sorted(ledgers,key=lambda w:w['start']) for f in w['parts']]
    assert issued==[p for p in read(RELEASE)['shards'] if '/fresh/' in p['path']]
    assert [s for ref in issued for s in read(open_pin(ref))['extra']['seeds']]==seeds
    with ProcessPoolExecutor(4,initializer=setup) as pool:
        for i,(c,ids,h,a,b,ex,u) in enumerate(pool.map(raw,zip(tapes,scores,data['parts'],[set(pilot)]*len(tapes)))):
            totals.update(c);orig.extend(ids);hard.extend(h);acts.extend(a);pairs.extend(b);repetitions.update(ex);events.update(u)
            if i%25==0:print('raw',i,totals['outside'],flush=True)
    assert len(pilot)==64 and repetitions==pilot and sorted(orig,key=rank)==reg['ordered']
    assert obj(Z/'recount.json.gz')==dict(totals=totals,hard=hard,choices=acts,pairs=pairs,pilot=len(pilot),
                       hash=reg['manifest'],events=[[*k,n] for k,n in sorted(events.items())])
    c,test=audit_offers();counts,t=fight_check()
    v=dict(counts=counts,events=t,shops=c,diagnostic=test)
    assert v==read(Z/'checked.json')
    return dict(verified=True,worlds=len(orig),pilot=len(pilot),first_pair=len(pairs),choices=len(acts),
                raw=totals,branches=counts,events=t,checks=c)
if __name__=='__main__':
    if sys.argv[1:]==['--all']:print(full())
    elif sys.argv[1:]==['--examples']:
        for r in EXAMPLES:print(json.dumps(example(*r),indent=2))
    elif sys.argv[1]=='menu':print(json.dumps(example('menu',sys.argv[2],int(sys.argv[3])),indent=2))
    elif sys.argv[1]=='battle':print(json.dumps(example('battle',sys.argv[2]),indent=2))
    else:raise ValueError('expected --all, --examples, menu ID STEP or battle ID')
