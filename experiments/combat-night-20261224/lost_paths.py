"""Decompose the route funnel AFTER the selected-arm register is sealed.
A shared prefix on a surviving candidate is only a lower bound for explored internal prefixes."""
from nbase import *
from ncp import csvtext
from statistics import fmean
def match(u):
    if u['chosen']is None:return None
    z=u['outcomes'][u['chosen']];return tuple(z[0]),z[1]
def lengths(path,candidates):
    k=0
    for c in candidates:
        for j,x in enumerate(zip(c,path)):
            if x[0]!=x[1]:break
            k=max(k,j+1)
    return k
def targetset(w):
    return {(tuple(x[0]),x[1]):x for x in w['outcomes']}
def evaluate(tag,subset=False):
    p=T/'roots'/tag;source=read(p/'done.gz');ledger=p/'main'
    proof=read(ledger/'second.gz')
    assert fh(ledger/'roots.gz')==proof['rows']and fh(p/'done.gz')==proof['proof']
    obs=read(ledger/'roots.gz');atlas={q['id']:j for j,q in enumerate(obs['P'])}
    trials=[];tapes=[];times=defaultdict(list);unpaid=[]
    for i,j in atlas.items():
        u=obs['P'][j];t=obs['W'][j]
        if not t['target']:continue
        if not (t['exclusive'] or any(pool[j]['lost']for pool in obs.values())):continue
        f=p/f'items/{i//128:04d}/{i}.gz'
        assert fh(f)==source['files'][str(i)][0]
        record=read(f);raw=record['data']
        w=raw['W'];a=raw['P'];target=match(w)
        wp=targetset(w);entry=wp[target];path,stop=target;pre=targetset(a);z=record['pub']
        first=entry[6];refs=[x[0]for x in a['outcomes']]
        base_shared=lengths(path,refs)
        label='W_only'if target not in pre else 'P_had_loss'
        alternatives=[dict(study=tag,id=i,cell=u['cell'],group=label,enc=record['enc'],master=u['world'],
                  turn=u['oldroot'],hp=z['board']['hp'],energy=z['board']['energy'],enemies=u['enemies'],pots=u['pots'],
                  stop=stop,length=len(path),path=' '.join(map(str,path)),first=z['legal'][path[0]],p_first=z['legal'][a['lead']],
                  reveal=int(any(x[1]=='unknown_draw' for x in w['reveals'])),p_prefix=base_shared,earliest=first,p_winner=a['chosen'],
                  w_score=entry[2],w_hp=entry[3],w_paid=entry[7],n_candidates=len(wp),p_candidates=len(pre))]
        tapes+=alternatives
        for name,c in raw.items():
            lookup=targetset(c);hit=target in lookup
            lcp=lengths(path,[x[0]for x in c['outcomes']])
            x=obs[name][j];assert x['id']==i and x['hit']==hit and x['found']==(hit and target not in pre)
            entered=lookup[target] if hit else None
            selected=match(c)
            identical=int(selected==target)
            assert x['deployed']==identical
            both=match(a)==target
            eq=hit
            if subset and stop=='C':
                eq=w['witness'][w['chosen']]in c['witness']
                assert not hit or eq
            row=dict(study=tag,id=i,cell=u['cell'],arm=name,group=label,enc=record['enc'],master=u['world'],
                stop=stop,turn=u['oldroot'],many=u['enemies']>1,pots=u['pots']>0,length=len(path),lcp=lcp,prefix=base_shared,
                earliest=first,taken=entered[6]if hit else None,shared=int(lcp>0),same_lead=int(path[0]==c['lead']),
                two_prefix=int(lcp>=2),two_possible=int(len(path)>1),target=int(hit),sem=int(eq)if subset else None,
                selected=identical,alt_select=int(selected is not None and selected!=target and hit),
                switch_reveal=int(selected is None and hit),p_old_choice=int(both),p_old_held=int(both and not hit),
                missing=int(not hit),failure=int(x['lose_win']),cost=x['cost']/1e6)
            assert not identical or hit
            trials.append(row)
    return trials,tapes
def report():
    rows,tapes=evaluate('late')
    prefix,extra=evaluate('latelink',True)
    assert len({x['id']for x in extra})==len(extra)
    by={(x['id'],x['arm']):x for x in rows}
    for z in prefix:
        x=by[z['id'],z['arm']]
        assert all(z[k]==x[k]for k in ('target','shared','same_lead','selected','id','cell','stop','lcp','group'))
        x.update(earliest=z['earliest'],taken=z['taken'],sem=z['sem'])
    measures=[];groups=defaultdict(list)
    for x in rows:
        names=['all',x['cell'],'multi'if x['many']else'single','pots'if x['pots']else'none','type/'+x['stop']]
        if x['earliest'] is not None:
            u=x['earliest']
            names+=['link','arrive/'+next(str(v)for v in(192,256,384,768,1024,1536,2048,2304,2560,2816)if u<=v)]
        elif x['sem']is not None:names+=['link','arrive/unspecified']
        for g in names:groups[x['group'],g,x['arm']].append(x)
    for (k,scope,name),q in sorted(groups.items()):
        counts={m:sum(z[m]for z in q)for m in ('target','selected','missing','alt_select','switch_reveal',
              'shared','same_lead','two_prefix','two_possible','p_old_choice','p_old_held','failure')}
        assert counts['target']==counts['selected']+counts['alt_select']+counts['switch_reveal']
        measures.append(dict(group=k,filter=scope,arm=name,n=len(q),donors=len({x['master']for x in q}),**counts,
            equated=sum(x['sem']or 0 for x in q),equiv_n=sum(x['sem']is not None for x in q),
            suffix_no_hit=sum(int(x['missing']and x['shared'])for x in q),policy_ms=fmean(x['cost']for x in q)))
    sources=put(T/'roots/late/funnel.gz',rows)
    hits=put(D/'FUNNEL.csv',csvtext(measures));paths=put(D/'LATE-ROUTES.csv',csvtext(tapes))
    put(D/'FUNNEL.json',dict(counts=hits,detail=sources,paths=paths,script=fh(Path(__file__)),
        late=fh(T/'roots/late/main/second.gz'),link=fh(T/'roots/latelink/main/second.gz'),
        coverage='W-only and separately P-had where at least one strategy lost the route. Terminal equivalence by exact path only. Shared prefix among retained deterministic paths is a lower bound on internal exploration.'))
    for v in measures:
        if v['group']=='W_only'and v['filter']=='all':print([v[x]for x in ['arm','n','target','selected','alt_select','switch_reveal','shared','same_lead']])
if __name__=='__main__':report()
