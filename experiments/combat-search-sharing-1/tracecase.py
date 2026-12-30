"""Recover paid local evidence on a small deterministic subset of roots."""
from buildduel import *
from fixedss import sample,query,Client,setting,closing
from casestrong import PICKS
from verifyss import decision
def instrument():
    v=duel(wave(patch(source())))
    x=once(v['math12.rs'],'"ss":q.note_ss,"menu":entries,','"details":q.narrative_ss(),"ss":q.note_ss,"menu":entries,')
    v['math12.rs']=once(x,'pub(super) fn execute(){',(HOME/'trace.rs').read_text('utf8')+'\npub(super) fn execute(){')
    return v
def trace(tag,group,series,layout,limit,flags,budget):
    prefix=OUT/'rawtrace'/series
    prefix.mkdir(parents=True,exist_ok=True)
    track=prefix/f'{time.time_ns()}.jsonl';offset=0
    cohort=sample(group)
    trial=[r for r in cohort if r['key']in PICKS]if group=='explore'else[]
    trial+=[r for r in cohort if r not in trial][:int(limit)]
    counts=Counter()
    with setting(D2=int(flags),D2_K=4,D2_FUEL=100,D2_PRICE=0,D2_TRACE=1,D2_OUT=str(track),
         SS1_PANEL=1,SS1_LAYOUT=int(layout[0]),SS1_PICK=int(layout[1]),SS1_K=int(layout[2]),SS1_WIDTH=int(layout[3:])),closing(Client(tag))as lab:
        for i,r in enumerate(trial):
            path=f"detail/{series}/{r['key']}.gz"
            if (OUT/path).exists():continue
            a=lab.wide(query(r),once=True,step_d=r['idx'],fuel=int(budget),trace=True,inspect=i<3)
            with track.open('rb')as d:
                d.seek(offset);z=orjson.loads(d.readline());offset=d.tell();assert not d.read()
            s=a['s'];decision(s,counts)
            orig=get(f"fixed/{series}/{r['key']}.gz")['s']
            for key in ('menu','j','risk','columns','fuel','depth','swaps','nodes','commits'):assert s[key]==orig[key],key
            for q,t in zip(s['ss'],orig['ss']):assert q[:7]==t[:7] and q[8:]==t[8:]
            save(path,orjson.dumps(dict(r=r,trace=z,s=s)))
            if i%10==0:info(i,r['key'],len(z['tree']))
    info('trace',counts)
if __name__=='__main__':
    if sys.argv[1]=='make':build(sys.argv[2],instrument())
    else:trace(*sys.argv[2:])
