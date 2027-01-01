"""Separate development audit: precommit to paired alternatives without looking at settlement."""
from panels12 import *
from native12 import INDEX
def select():
    pool=[]
    with closing(Probe()) as pr:
        for r in old.records('dev'):
            k=r['id'];file=old.OLDW/f'collect/{k}.gz'
            if not file.exists():continue
            src=read(file);assert src['r']['donor']==r['donor']
            for z in src['menus']:
                s=z['prefix'];words=z['words'];pick=z['plan']
                assert src['tape'][len(s):len(s)+len(words[pick])]==words[pick]
                tr=pr(k,s,3,2048);f=tr['nodes']
                assert f[0]['b']==z['q']['board']
                if tr['unresolved']:continue
                qs=queries(f[0]['b']);answers=evaluate(f,qs)
                for i,y in enumerate(answers):
                    if not y['hits']or 0 in y['hits']:continue
                    # Only achievements reached by the committed prefix count. No
                    # guessed suffix, no pending choice and no use of W.
                    successes=[moves(f,j)for j in y['hits']]
                    successes=[u for u in successes if not any(u[:len(v)]==v and len(u)>len(v)for v in z['barriers'])]
                    if not successes:continue
                    member=[a for a,w in enumerate(words) if any(w[:len(u)]==u for u in successes)]
                    if pick in member:continue
                    if member:alt=words[member[0]]
                    else:alt=min(successes,key=lambda u:(len(u),u))
                    assert not any(alt[:len(v)]==v and len(alt)>len(v)for v in z['barriers'])
                    typ='declined' if member else 'absent'
                    pool.append(dict(id=k,donor=r['donor'],prefix=s,root=sig(z['q']['board']),type=typ,q=list(qs[i]),i=i,
                        words=[words[pick],alt],indices=member,menu=words,pick=pick,cols=16))
    jobs=[];seen=set()
    for kind in ('absent','declined'):
        c=Counter()
        for _ in range(12):
            z=min((x for x in pool if x['type']==kind and x['root']not in seen),
                key=lambda x:(c[x['q'][0]],sig([x['root'],x['i'],12031])),default=None)
            if not z:break
            seen.add(z['root']);c[z['q'][0]]+=1;jobs.append(z)
        print(kind,c,flush=True)
        assert len(c)>=3 and sum(c.values())>=8
    save(W/'tasks/opportunity.json',jobs)
if __name__=='__main__':select()

