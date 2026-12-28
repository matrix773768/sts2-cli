"""Supplement the unmodified kit scorer. Never rank on a survivor or coverage subset."""
from siteeb import *
import ebscore as score
import argparse,re
COLUMNS=('panel','slot','public','arm','status','won','settled','paid','drink','discard','whole_ns','receipt')
def coverage(rows,m,pin,quota,want_p):
    scope={r['slot']:r for r in m['rows']if r['rank']<=quota}
    allrows={r['slot']:r for r in m['rows']}
    chosen={};arms=set()
    for r in rows:
        check(set(r)==set(COLUMNS)and all(v is not None for v in r.values()),'invalid CSV columns')
        s=r['slot']
        check(s in allrows and s not in chosen,'unknown or duplicate slot')
        check(r['panel']==pin and r['public']==allrows[s]['public'],'condition mismatch')
        check(r['arm']and r['arm']==r['arm'].strip()and (r['arm']=='P')==want_p,'wrong arm')
        check(bool(r['status'].strip())and r['status']==r['status'].strip()and r['status']!='missing','bad status')
        if r['status']=='FULL':
            check(bool(re.fullmatch('[a-f0-9]{64}',r['receipt'])))
            vals={k:int(str(r[k]))for k in COLUMNS[5:11]}
            check(str(r['won'])in ('0','1') and (vals['settled']>0)==bool(vals['won']) and min(vals.values())>=0 and vals['whole_ns']>0)
        chosen[s]=r;arms.add(r['arm'])
    check(len(arms)<=1,'more than one arm')
    if set(chosen)-set(scope):check(set(chosen)==set(allrows),'provide a full table or only the requested prefix')
    groups={}
    for name in ('All',*panel.ROOMS,*STRATA):
        c=Counter(chosen[k]['status']if k in chosen else 'missing'for k,v in scope.items()if name in ('All',v['room'],v['enc']))
        groups[name]=dict(expected=sum(c.values()),full=c['FULL'],status=c)
    return dict(arm=next(iter(arms),None),groups=groups),[chosen[k]for k in scope if k in chosen]
def compare(m,pin,reference,candidate,quota=None,draws=2000):
    check(m['version']==panel.SCOPE and bool(re.fullmatch('[0-9a-f]{64}',pin)))
    panel.validate(m['rows'],m['quota'])
    q=m['quota'] if quota is None else quota
    check(q in panel.TIERS and q<=m['quota'])
    aa,ar=coverage(reference,m,pin,q,True);bb,br=coverage(candidate,m,pin,q,False)
    out=dict(panel=pin,quota=q,coverage=dict(reference=aa,candidate=bb),rankable=False)
    if any(t['groups']['All']['full']!=12*q for t in (aa,bb)):return out
    a,b=[score.score_subset(r,m,pin,q)for r in (ar,br)]
    out.update(score.pair(a,b,draws),rankable=True)
    for name,idx in score.groups(a):
        shared=[s for s in idx if a[s]['won']and b[s]['won']]
        row=out['pairs'][name]
        row.update(survivor_extra_drinks=score.avg(b[s]['drink']-a[s]['drink']for s in shared),
            survivor_extra_discards=score.avg(b[s]['discard']-a[s]['discard']for s in shared),
            extra_discards=score.avg(b[s]['discard']-a[s]['discard']for s in idx),
            over_20x_slots=[s for s in idx if b[s]['whole_ns']>20*a[s]['whole_ns']])
        check(row['over_20x']==len(row['over_20x_slots']))
    return out
if __name__=='__main__':
    kit()
    cli=argparse.ArgumentParser()
    cli.add_argument('manifest',type=Path)
    cli.add_argument('reference',type=Path)
    cli.add_argument('candidate',type=Path)
    cli.add_argument('--quota',type=int,choices=panel.TIERS)
    cli.add_argument('--out',type=Path,required=True)
    a=cli.parse_args()
    pin=digest(a.manifest)
    check(pin==read(DOC/'PANEL.json')['manifest'],'wrong manifest')
    check(OUT.parent not in a.out.resolve().parents and ROOT not in a.out.resolve().parents,'choose a separate private results directory')
    result=compare(read(a.manifest),pin,table(a.reference),table(a.candidate),a.quota)
    write(a.out,result)
    print('rankable',result['rankable'],'coverage',result['coverage']['candidate']['groups']['All'])
