"""Assemble a standard and a difficult opportunity series. No private outcomes used.
All eligible rows retained; calibration uses the earlier 41 disclosed cases only."""
import nchance as nc
from nbase import *
DEEPER=T/'deeper'
def scan(tag,regular):
    f=T/'roots'/tag;done=read(f/'done.gz');s=read(f/'main/second.gz')
    assert fh(f/'done.gz')==s['proof']and not s['disagreement'] and done['lock']==fh(f/'lock.json')
    rows=read(f/'roster.gz');assert fh(f/'roster.gz')==read(f/'lock.json')['roster']
    held={v[3]for v in read(T/'roles.gz')['late_roots_only']}
    for i,v in enumerate(rows):
        if regular is not None and (tag,i)not in regular:continue
        q=nc.stream(f,i)
        assert fh(q)==done['files'][str(i)][0]
        j=read(q);assert j['id']==i and sig(v)==j['ticket']and v['master']not in held
        if j['force']is None:yield 'empty',None;continue
        a=j['data']['P'];b=j['data']['W']
        if a['chosen'] is None or a['outcomes'][a['chosen']][1]!='C':yield 'non-C',None;continue
        direct=[(ix,x)for ix,x in enumerate(a['reveals'])if len(x[0])==1 and x[1]=='unknown_draw'and x[3]=='card']
        if not direct:yield 'no-direct-card',None;continue
        cost=any(x[1]=='win'for x in a['outcomes'])
        ix,draw=direct[0]
        def actions(arm,rec):
            index=rec['chosen']
            if index is None:
                return dict(path=[rec['lead']],witness=dict(kind='single',origin=arm,index=None,table='lead'))
            row=rec['outcomes'][index]
            return dict(path=row[0],witness=dict(kind=row[1],origin=arm,index=index,table='outcomes'))
        paths={'P':actions('P',a),'W':actions('W',b),
               'draw':dict(path=draw[0],witness=dict(kind='unknown_draw',origin='P',index=ix,table='reveals',card=draw[4]))}
        assert draw[0][0]!=paths['P']['path'][0]
        b0,prefix=nc.restore(v)
        assert j['force']==prefix and j['locator']==nc.locator(b0)
        if 'seed'in v:assert v['seed']==b0['seed']
        row=dict(v,seed=b0['seed'])
        assert sig(j['pub'])==a['position']==b['position']
        agree=any(t[:2]==draw[:2] for t in b['reveals'])
        out=dict(root=tag,i=i,row=row,pub=j['pub'],force=prefix,paths=paths,
                 raw_hash=fh(q),role='challenge' if tag=='ah1'else 'ordinary',
                 saturated=a['stats']['budget_frontiers']>0,w_access=agree,
                 protected=cost,w_protected=any(x[1]=='win'for x in b['outcomes']))
        if regular is not None:
            z=regular[tag,i]
            assert all(out[k]==z[k]for k in ['force','pub','row'])and paths['draw']==z['paths']['draw'] and paths['P']==z['paths']['P']
        yield 'opportunity',out
def lock(tag,k,eval_n,fast,*tags):
    assert read(T/'root-freeze.json')['choice']['fast']==fast
    assert tag.isalnum() and 'late'not in ''.join(tags)
    pilot=tags==('a1','ah1')
    assert pilot or all(v in ('ladder','more12','more13','more14')for v in tags)
    sheet=read(nc.CH/'frozen/plans_draw.gz')
    past={(t['root'],t['i']):t for t in sheet}if pilot else None
    prior=set();out=[];meter=defaultdict(Counter)
    for label in tags:
        for why,v in scan(label,past):
            meter[label][why]+=1
            if not v:continue
            stamp=sig([v['row']['master'],v['row']['j'],v['force']])
            if stamp in prior:
                meter[label]['duplicate']+=1;continue
            prior.add(stamp);out.append(v)
    if pilot:assert len(out)==len(sheet)==41
    roster=sorted(out,key=lambda v:sig(['D2/order',v['row']['master'],v['row']['j'],v['force']]))
    assert len(roster)>0
    paid=put(nc.CH/'frozen'/f'plans_{tag}.gz',roster)
    meta=dict(id=tag,at=now(),k=int(k),evaluation=int(eval_n),reference=fast,role='calibration'if pilot else'fresh public development',
       sources={u:fh(T/'roots'/u/'main/second.gz')for u in tags},counts=dict(meter),eligible=len(roster),roster=paid,
       script=fh(Path(__file__)),arithmetic='Native D2 after P or first legal one-card direct unknown draw vs P; D2 also after fast Width where it commits C and has that draw edge. No changes if guaranteed victory. Mean J=32 capped P continuation at two C stops or actual terminal, difference strictly above 1 for replacement, common external keys, missing => keep. No extra battle quotas.',
       diagnostic='D1 read from same paid D2 stream, and independent evaluation of P / W / immediate draw. Shared identical commitments. No HP data available for steering dose within a cohort.')
    print(put(DEEPER/(tag+'-roster.json'),meta),tag,len(roster),dict(meter),Counter(x['paths']['draw']['witness']['card']for x in roster))
if __name__=='__main__':lock(*sys.argv[1:])
