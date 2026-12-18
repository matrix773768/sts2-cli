"""Engineering only. Check v2 on pilot, and look for known positive hooks on P0 training tapes."""
from entrance import *
from observe import paths
def main():
    safe();slot=Z/'work'/'fixtures';slot.write_bytes(b'null');os.environ['CD1_SLOT']=str(slot);pipe=Pipe('witness');seq=read(Z/'pilot/worlds.json')
    summary=Counter();allrows=[];tests=[];start=time.perf_counter()
    for p in seq['refs']:
        x=load(p);a=x['answer'];assert a['certified'] and a['tensor']==WEIGHT['hash']
        t=x['assignment'];q,_,_=material(t)
        slot.write_bytes(packed(q))
        w=a['world'];z=pipe.ask(dict(seed=q['seed'],prefix=[] if q['standard'] else q['prefix'],tape=w['tape'],paths={str(v['step']):paths(v) for v in w['search_log']}))
        # Witness Driver receives the standard adapter request through its own slot.
        assert z['root']==x['pre'] and z['death']==x['trace']['death'] and z['end']==x['trace']['end']
        for r,before in zip(z['rows'],x['trace']['rows'],strict=True):
            assert all(r[k]==v for k,v in before.items() if k!='events')
            summary.update(e.split()[0] for e in r['events'])
        allrows.append([t['unit'],sig(z)])
    elapsed=time.perf_counter()-start
    print('pilot 2',elapsed,summary,flush=True)
    roster=read(Z/'roster.json');nat=load(roster['eligible'])
    for tag in FOCUS:
        take=0;tried=0
        for u,j,n,*_ in sorted([r for r in nat if r[5].get(tag)],key=lambda r:digest('fixture',tag,r[0])):
            rows,_=block(True,j);r=rows[n]
            meta=read(open_pin(r['raw']));hist=load(meta['extra']['bundle'])[r['receipt']]
            idx=load(meta['index'])['fights'][r['ordinal']]
            assert idx['partition']=='train' and hist['seed']==r['seed'] and idx['room']=='Boss'
            tape=hist['tape'][r['start']:idx['last']+1];names=[v[1] for v in load(meta['public'])['fights'][r['ordinal']]['actions']]
            left,right=roster['rules'][tag]
            # No card identity in raw PlayCard. Use the original complete tape and inspect physical triggers.
            q=dict(seed=r['seed'],prefix=r['prefix'],standard=False)
            slot.write_bytes(packed(q));z=pipe.ask(dict(q,tape=tape));tried+=1
            assert z['root']['entry']==r['public'] and z['root']['opening']==r['opening']
            assert [v['name'] for v in z['rows']]==names
            events=[e for row in z['rows'] for e in row['events']]
            hit=any((e.startswith(('feel ','dark ','ash ')) if tag=='exhaust' else e.startswith(('jug ','slam ','keep '))) for e in events)
            if tried<=2 or hit:
                tests.append(dict(tag=tag,uid=u,hit=hit,ref=r['raw'],ordinal=r['ordinal'],receipt=r['receipt'],trace=z))
            if hit:take+=1
            if take>=3 or tried>=32:break
        print('fixture',tag,tried,take,flush=True)
    print(put(Z/'fixtures.json',dict(proof=stable(Z/'tests.json.gz',tests),selected=allrows,seconds=elapsed,events=summary,
          version=pin(B/'witness2.json'))))
if __name__=='__main__':main()
