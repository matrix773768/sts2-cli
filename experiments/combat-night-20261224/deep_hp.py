"""Public P menu contrast. No W label, actual reveal, continuation or key selects a root.
The column "draw" in the common two-arm runner is an alias for the rival C route in this study.
"""
from nbase import *
import nchance as nc
from deep_roster import DEEPER
def rival(a):
    c=a['chosen'];rows=a['outcomes']
    if c is None or rows[c][1]!='C':return 'not-C',None
    if any(r[1]=='win'for r in rows):return 'protected',None
    if rows[c][2]is None:return 'unpriced',None
    near=defaultdict(list);row=rows[c]
    for i,r in enumerate(rows):
        if r[1]!='C'or r[2]is None or i==c:continue
        gap=row[2]-r[2];diff=r[3]-row[3]
        if abs(diff)>=2 and 0<gap<=2:near['trade'].append([gap,i])
        if not diff and .05<=gap<=.5:near['equal'].append([gap,i])
    for label in ('trade','equal'):
        if near[label]:return label,min(near[label])[1]
    return 'other',None
def path(a,i,arm,card=None):
    if i is None:
        return dict(path=[a['lead']],witness=dict(kind='single',origin=arm,index=None,table='lead'))
    row=a['outcomes'][i]
    return dict(path=row[0],witness=dict(kind=row[1],origin=arm,index=i,table='outcomes',card=card,
                                         score=row[2],hp=row[3]))
def lock(tag,steps,qn,limit,source='more13'):
    # Source identities are registered as public fixed battles and spare metadata only.
    assert tag.isalnum()and source in ('more13','more14')
    f=T/'roots'/source
    plan=read(f/'lock.json');done=read(f/'done.gz')
    assert plan['build']=='n12' and plan['source']=='extra6144'
    assert fh(f/'lock.json')==done['lock'] and fh(f/'roster.gz')==plan['roster']
    assert read(f/'exact.json')['ledger']==fh(f/'done.gz')
    ref=read(f/'main/second.gz')
    assert ref['proof']==fh(f/'done.gz')and not ref['disagreement']
    held={r[3]for r in read(T/'roles.gz')['late_roots_only']}
    names=read(f/'roster.gz');entries=defaultdict(list);counts=Counter()
    frozen=[]
    for i,v in enumerate(names):
        assert v['master']not in held
        h=nc.stream(f,i);assert fh(h)==done['files'][str(i)][0]
        q=read(h);assert q['ticket']==sig(v)and q['id']==i
        if q['force']is None:counts['empty']+=1;continue
        label,j=rival(q['data']['P']);counts[label]+=1
        if j is None:continue
        digest=sig(['D2/resources/select1',v['master'],v['j'],q['force']])
        entries[label].append((digest,i,j))
    for label in ('trade','equal'):
        for _,i,j in sorted(entries[label])[:int(limit)]:
            v=names[i];h=nc.stream(f,i)
            q=read(h);a=q['data']['P'];w=q['data']['W']
            assert rival(a)==(label,j)
            b,tape=nc.restore(v)
            assert tape==q['force'] and nc.locator(b)==q['locator']
            assert sig(q['pub'])==a['position']==w['position']
            paths={'P':path(a,a['chosen'],'P'),'W':path(w,w['chosen'],'W'),'draw':path(a,j,'P','rival_C')}
            # Fast W remains a width-only control here. Its price never assumes free access to a P runner-up.
            frozen.append(dict(root=source,i=i,row=dict(v,seed=b['seed']),pub=q['pub'],force=tape,paths=paths,
                               raw_hash=fh(h),role=label,saturated=a['stats']['budget_frontiers']>0,
                               w_access=False,protected=False,w_protected=any(r[1]=='win'for r in w['outcomes'])))
    assert frozen and len({q['i']for q in frozen})==len(frozen)
    roster=sorted(frozen,key=lambda v:sig(['D2/order',v['row']['master'],v['row']['j'],v['force']]))
    payment=put(nc.CH/'frozen'/f'plans_{tag}.gz',roster)
    meta=dict(id=tag,k=int(steps),evaluation=int(qn),reference='N2816m28',at=now(),
       role='secondary prespecified P C contrasts, public development',sources={source:fh(f/'main/second.gz')},
       counts=counts,eligible=len(roster),max_per_group=int(limit),roster=payment,script=fh(Path(__file__)),
       arithmetic='Select from P only. No winning route, P chooses C. First consider a lower C within 2 points and HP differs by 2 or more, else same HP and 0.05-0.5 gap. Min difference then earliest menu index. Choose either P or this C, apply same D2 rule as draw study. W has no D2 here.',
       diagnostic='draw is the C rival, not a reveal. Views and hand sizes describe played outcomes only. W observed after roster selection.')
    print(put(DEEPER/(tag+'-roster.json'),meta),counts,Counter(q['role']for q in roster))
if __name__=='__main__':lock(*sys.argv[1:])
