"""Trace only the first unmatched edge. Retain all original failures unchanged."""
from panel12 import *
def locate(lab,r,t):
    f,=lab.p(**api.hdr(r['prefix']),init=True,history=True)
    bars,g=opening(f,lab.u);assert not bars
    s=g.init
    for i,(idx,a)in enumerate(zip(t['tape'],t['codes'],strict=True)):
        assert w.compare8(g,s,lab.u,f)[a]==idx
        nf,=lab.p(actions=[idx])
        b=f['board']
        try:
            if 'board'not in nf and g.enemy==202:y,bill,n,d=kin_last(lab.u,g,s,a,nf)
            else:y,bill,n,d=lab.advance(g,s,a,lab.u,b['hp'],nf,[0]*3)
        except rules.wide1.EXCEPTIONS as ex:
            assert i+1==len(t['codes'])
            cost,_,_,den,rows=lab.u.step(g,s,a)
            assert sum(p for p,_ in rows)==den
            view=nf.get('board')
            def summary(items):
                return '|'.join(str(a)for a in sorted(set(items))[:12])
            def health(v):
                return sum(v[3:6])+v[60]+(v[377]if g.enemy==201 else 0)
            def prop(x):return [(k,h)for k,h in enumerate(x[3:])if h]
            first=[str(n)for n in rows[0][1][:3]]+prop(rows[0][1])
            hand=sum(s[0].to_bytes(16,'little'))
            return dict(action=g.label(a),turn=b['turn'],step=i+1,paid=sum(max(0,h-k)for h,k in nf['paid']),
                cost=cost,rows=len(rows),actual_enemy=sum(e['hp']for e in view['enemies'])if view else '',
                math_enemy=summary(health(v)for _,v in rows),actual_hand=len(view['hand'])if view else '',
                math_hand=summary(sum(v[0].to_bytes(16,'little'))for _,v in rows),pre_hand=hand,
                items='|'.join(g.original_pots),relics='|'.join(sorted(g.rel))),dict(before=b,after=view,
                    state=[str(h)for h in s[:3]]+prop(s),first=first,code=g.code,move=a)
        assert t['paid'][i]==bill
        s,f=y,nf
    return dict(action='search-or-menu',step=len(t['tape'])),{}
def run():
    _,lock=locked()
    review=get('review.gz')
    todo={(r['group'],r['slot'])for r in review['rows']if r['status']=='gap'}
    items=[(g,it)for g,it in ordered()if (g,it['slot'])in todo]
    bun=api.p.bundle()if any(it['source']=='eb'for _,it in items)else None
    rows=[]
    with closing(api.pv.g.Probe('g3'))as probe,closing(Compact())as lab:
        for group,it in items:
            slot=it['slot']
            x=get(f'physical/{group}/{slot}.gz')
            assert x['lock']==lock
            r=source(it,probe,bun)
            note=dict(group=group,slot=slot,enc=r['prefix']['enc'],failed=x['failed'])
            if x.get('math'):
                data,debug=locate(lab,r,x['math'])
                note.update(data)
                save(f'gaps/{group}/{slot}.gz',orjson.dumps(debug))
            rows.append(note)
            info(slot,note.get('action'),note['failed'])
    if rows:
        import report12
        report12.export('GAPS.csv',rows)
if __name__=='__main__':run()
