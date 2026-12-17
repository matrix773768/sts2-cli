"""Single read-only reduction from all published receipts. Pilot dry run writes nothing."""
from lab15 import *
from panels15 import archive
from diagnostics15 import *
from queue15 import files,done

def study(phase):
    gate(0,False)
    release=phase=='confirm'
    data,rec,profile=archive(phase,release)
    finished=release and rec['complete'] and read(DOSE)['tier']!='engineering'
    if release:
        assert read(DOSE)['battles']==rec['metrics']['scheduled']
        assert read(RES/'preregister.json')==read(RULE) and fast(RES/'questions.json.gz')==fast(files(phase))
        assert read(RULE)['at']<read(DOSE)['at']<=fast(files(phase))['at']
    out={};wrows=[];slices=[];strategy=[];alive=[];death=[];rows=[]
    for tag,a in data.items():
        modes=selections(a)
        pairs={k:contrast(modes[x],modes[y]) for k,(x,y) in PAIRS[tag].items()}
        stats=summarize(tag,a,pairs,finished,wrows,slices)
        strategy.extend(strategy_rows(tag,a,modes))
        raw=mortality(a)
        alive.extend(dict(panel=tag,**v) for v in raw)
        death.extend(dict(panel=tag,**v) for v in collapse_death(raw))
        out[tag]=dict(**costs(a,tag),effects=stats)
        if tag=='F':
            rows,bins=optimism(a,modes,pairs)
            if release:
                table('five_decisions.csv',rows)
                table('gap.csv',bins)
        else:
            diag,split=measurements(a)
            diag_out=metrics(diag,split)
            if release:
                table('calibration.csv',diag_out)
                table('calibration_questions.csv',diag)
                table('novelty.csv',split)
        print('panel',tag,len(a['world']),len(stats),len(raw),flush=True)
    if release:
        tables={'paired':wrows,'subgroups':slices,'methods':strategy,'mortality':death,'mortality_questions':alive}
        for name,m in tables.items():table(name+'.csv',m)
        emit('summary.json',dict(panels=out,finished=finished,scheduled=rec['metrics']['scheduled'],
           complete=rec['complete'],measurements=rec['metrics'],prereg=sha(RULE),dose=sha(DOSE),prediction_lock=sha(files(phase)),
           batch=sha(done(phase)),reduction={k:sha(HERE/k) for k in ('rp_report15.py','panels15.py','metrics15.py','diagnostics15.py')}))
    print('reduced',phase,len(rows),len(diag),len(wrows),elapsed(),flush=True)
if __name__=='__main__':study(sys.argv[1])
