"""Replay recorded moves only and locate the first public transition mismatch."""
from panel11 import *
def explain(lab,r,x):
    f,=lab.p(**api.hdr(r['prefix']),init=True,history=True)
    bars,g=opening(f,lab.u)
    assert not bars
    s=g.init
    for i,(idx,a)in enumerate(zip(x['tape'],x['codes'],strict=True)):
        assert w.compare8(g,s,lab.u,f)[a]==idx
        b=f['board']
        nf,=lab.p(actions=[idx])
        try:
            if 'board'not in nf and g.enemy==202:y,bill,n,d=kin_last(lab.u,g,s,a,nf)
            else:y,bill,n,d=lab.advance(g,s,a,lab.u,b['hp'],nf,[0]*3)
        except rules.wide1.EXCEPTIONS as ex:
            assert i+1==len(x['codes'])
            cost,_,_,den,rows=lab.u.step(g,s,a)
            target=nf.get('board',{})
            paid=sum(max(0,before-after)for before,after in nf['paid'])
            def ranges(xs):
                xs=sorted(set(xs))
                return '|'.join(map(str,xs[:9]))
            def health(t):
                return sum(t[3:6])+t[60]+(t[377]if g.enemy==201 else 0)
            return dict(reason=signature(ex),step=i+1,turn=b['turn'],action=g.label(a),
                actual_paid=paid,base_cost=cost,branch_count=len(rows),
                actual_hand=len(target.get('hand',[])) if target else '',
                math_hand=ranges(sum(y[0].to_bytes(16,'little'))for _,y in rows),
                actual_enemy=sum(e['hp'] for e in target.get('enemies',[])) if target else '',
                math_enemy=ranges(health(y)for _,y in rows) if g.enemy!=206 else '',
                items='|'.join(g.original_pots),relics='|'.join(sorted(g.rel)))
        assert x['paid'][i]==bill
        s,f=y,nf
    return dict(reason='search-or-binding',step=len(x['codes']))
if __name__=='__main__':
    lock=locked()
    gaps={(r['group'],r['slot']) for r in get('review.gz')['rows'] if r['status']=='gap'}
    entries=[(group,it)for group,it in ordered()if (group,it['slot'])in gaps]
    records=[]
    bun=api.p.bundle()
    with closing(api.pv.g.Probe('g3'))as pr,closing(Tree())as lab:
        for g,it in entries:
            z=get(f"physical/{g}/{it['slot']}.gz")
            assert z['lock']==lock
            r=source(it,pr,bun)
            details=explain(lab,r,z['math'])
            rec=dict(group=g,slot=it['slot'],enc=r['prefix']['enc'],**details)
            info(rec['slot'],rec['enc'],details.get('action'),details['reason'])
            records.append(rec)
    if records:
        keys=list(dict.fromkeys(k for r in records for k in r))
        write(DOC/'GAPS.csv',csvbytes([{k:r.get(k,'')for k in keys} for r in records]))
