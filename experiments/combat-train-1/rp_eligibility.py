"""An unresolved later event must not right-censor a previous eligible entrance."""
from rp_collect import *
def recover(dat,tr):
    rec=dat['record'];s=dat['seed']
    data=rec['data'];w=data['world'];out=[]
    assert data['verified'] and data['verification']=='FULL' and not dat['ok']
    actual={f['entry_step']:f for f in w['settled']}
    open_hard=[v['step'] for v in w['ov_fights'] if v['entry']['act']==2 and v['room'] in TIERS and v['step'] not in actual]
    # No unresolved Hard entrance is silently excluded.
    assert not open_hard,open_hard
    for j,a in enumerate(rec['entries']):
        fixed=actual[a['start']]
        assert nv.entry_record(w,fixed)==a
        stop=fixed['actions'][-1][0]+1
        x=tr.run(s,w['tape'][:stop]);proof=x['fights'][-1]
        assert proof['permanent']==a['public']
        assert all(proof[k]==v for k,v in fixed.items() if k not in ('deck','cs'))
        assert proof['deck']==[w['cards'][i] for i in fixed['deck']]
        assert [t[:2] for t in proof['cs']]==fixed['cs']
        out.append([j,a['room'],a['start'],a['encounter']])
    return out,dict(seed=s,status=data['status'],stop=len(w['tape']),room=w['ov_fights'][-1]['room'],
                    encounter=w['ov_fights'][-1]['enc'],proved=out,unresolved_hard=open_hard)
def main():
    guard();q=read(LOCK);verify_code(q['code'])
    ref=R/'confirmation/parents.json.gz';source=obj(ref);info=[];out=[];counts=Counter()
    t=Trace()
    try:
        for s,z,items,ok in source['parents']:
            if not ok:
                raw=obj(open_pin(z));assert raw['seed']==s
                items,proof=recover(raw,t);info.append(proof)
            out.append([s,z,items,ok or bool(items)])
            counts.update(set(x[1] for x in items))
    finally:t.close()
    assert len(out)==q['level']['donors']
    print(stable(R/'eligible.json.gz',dict(source=pin(ref),parents=out,exceptional=info,counts=counts,reader=sha(Path(__file__)))),
          counts,info,flush=True)
if __name__=='__main__':main()
