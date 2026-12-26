"""Freeze the tested adapter and keep actual runs separate from offline proofs."""
from vitalqa5 import *
from proof5 import certify
from floor5 import main
def wider(g,s,m,allowed,step):
    try:return fast(g,s,m,allowed,step)
    except ValueError as exc:
        assert exc.args[0][0]=='budget'
        logs=exc.args[0][1]
    for limit in [6000000,50000000]:
        a=stamp(m);q=m.solve(g,s,1,3,limit,350000);b=stamp(m)
        logs.append(dict(t=1,wall=b[0]-a[0],cpu=b[1]-a[1],peak=b[2],answer=q,budget=limit))
        if 'act'in q:return q['act'],logs
    raise ValueError(('extended-budget',logs))
def snap(version):
    store(f'snap/{version}.gz',{p.name:p.read_text('utf8')for p in HOME.glob('*')if p.suffix in ['.rs','.py']})
def batch(ver,tag,rows,domain='dev',choose=fast):
    diff=read(J/f'diff/{tag}.json')
    assert not diff['bad'] and diff['backend']==ver
    certtag='c'+tag[1:]
    if not (J/f'extension/{tag}/{domain}-checked.json').exists():actual(ver,domain,rows,tag,choose)
    for k in rows:
        f=real(k,domain)
        series(ver,tag,k,f,range(1,11),8000000,350000)
        values=[read(p)for p in sorted((J/f'profile/{tag}/{k}').glob('*.json'))]
        t=next((row['depth']for row in reversed(values)if 'stop'not in row['r']),1)
        p=J/f'cert/{certtag}/{k}-0-{t}/checked.json'
        v=read(p)if p.exists()else certify(ver,certtag,k,f,t)
        print(k,t,v['status'],flush=True)
    main([certtag])
if __name__=='__main__':
    if sys.argv[1]=='snap':snap(sys.argv[2])
    elif sys.argv[1]=='e8b':batch('m9','e8a',BATCH8,choose=wider)
    elif sys.argv[1]=='e21b':batch('m24b','e21b',BATCH21,choose=wider)
    elif sys.argv[1]=='e21a':batch('m24','e21a',BATCH21,choose=wider)
    elif sys.argv[1]=='e20a':batch('m22','e20a',BATCH20,choose=wider)
    elif sys.argv[1]=='e19b':batch('m21b','e19b',BATCH19,choose=wider)
    elif sys.argv[1]=='e19a':batch('m21','e19a',BATCH19,choose=wider)
    elif sys.argv[1]=='e18a':batch('m20','e18a',BATCH18,choose=wider)
    elif sys.argv[1]=='e17a':batch('m19','e17a',BATCH17,choose=wider)
    elif sys.argv[1]=='e16a':batch('m18','e16a',BATCH16,choose=wider)
    elif sys.argv[1]=='e15a':batch('m17','e15a',BATCH15,choose=wider)
    elif sys.argv[1]=='e14a':batch('m16','e14a',BATCH14,choose=wider)
    elif sys.argv[1]=='e13a':batch('m15a','e13a',BATCH13,choose=wider)
    elif sys.argv[1]=='e12a':batch('m14','e12a',BATCH12,choose=wider)
    elif sys.argv[1]=='e11a':batch('m13a','e11a',BATCH11,choose=wider)
    elif sys.argv[1]=='e10b':batch('m11','e10b',BATCH10,choose=wider)
    elif sys.argv[1]=='e10a':batch('m11','e10a',BATCH10,choose=wider)
    elif sys.argv[1]=='e9a':batch('m10a','e9a',BATCH9,choose=wider)
    elif sys.argv[1]=='e8a':batch('m9','e8a',BATCH8)
    elif sys.argv[1]=='e7a':batch('m8a','e7a',BATCH7)
    elif sys.argv[1]=='e6b':batch('m7b','e6b',BATCH6)
    elif sys.argv[1]=='e6a':batch('m7','e6a',BATCH6)
    elif sys.argv[1]=='e5a':batch('m6a','e5a',BATCH5)
