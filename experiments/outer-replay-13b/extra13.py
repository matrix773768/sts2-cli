"""The user's +45 minutes is a wall-clock amendment only. No data, protocol or parameter changes."""
import lab13b as b
import sys
NOTE=b.JOB/'design/additional-time.json'
EARLY={'rp_scores13','rp_fights13'}
LATE={'rp_meter13','rp_inspect13','rp_review13','rp_report13'}
def terms():
    assert b.sha(b.RULE)=='559611ca729c9e8b36358774a7a1d25c020395d09919da88b105bad655c7b71d'
    delta=b.timedelta(minutes=45)
    return dict(rule=b.sha(b.RULE),original=b.end.isoformat(),until=(b.end+delta).isoformat(),
          original_production=(b.end-b.timedelta(minutes=21)).isoformat(),
          production=(b.end+delta-b.timedelta(minutes=21)).isoformat(),
          drain=(b.end+delta-b.timedelta(minutes=4)).isoformat(),seconds=2700,
          scope='User approved up to 45 additional minutes to finish both preassigned panels only.')
def extend():
    note=b.read(NOTE)
    assert note['terms']==terms() and note['recorded']<b.end.isoformat()
    for m in [b,b.d,b.base,b.base.infra,b.base.env]:
        m.END=b.datetime.fromisoformat(note['terms']['until'])
    for m in [b,b.d]:
        m.CUTOFF=b.datetime.fromisoformat(note['terms']['production'])
        m.DRAIN=b.datetime.fromisoformat(note['terms']['drain'])
    assert b.FLOOR==110000000000
if __name__=='__main__':
    if sys.argv[1]=='register':
        b.gate()
        assert not (b.JOB/'model/predictions.json.gz').exists()
        assert not any((b.JOB/'samples'/k).exists() for k in ['A','B','TA','TB'])
        b.put5(NOTE,dict(terms=terms(),recorded=b.now().isoformat(),rule=b.pin(b.RULE),
                         source=b.pin(b.JOB/'design/unscored.json.gz'),ordered=b.pin(b.JOB/'training/ordered.json.gz')))
        print(b.sha(NOTE),terms())
    else:
        extend()
        op=sys.argv[1]
        assert op in EARLY|LATE
        # Only the supervisor gets the later deadline for non-production jobs.
        if op in LATE:b.CUTOFF=b.DRAIN
        sys.argv.insert(1,'rp_extended13')
        b.guarded()
