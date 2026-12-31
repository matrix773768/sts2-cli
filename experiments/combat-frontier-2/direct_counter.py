"""Same public prefix nomination diagnostic for the third native formulation."""
import inspect
import opportunity
from opportunity_read import *
from direct_trial import methods
def register():
    s=inspect.getsource(opportunity.register)
    for a,b in (("dev/long/","dev/third/"),("    n=32","    n=24"),("opport","proposal")):
        assert s.count(a)>=1
        s=s.replace(a,b)
    env=dict(vars(opportunity),styles=methods)
    exec(s,env)
    env['register']()
def aggregate():
    spec=get('recheck/proposal.gz')
    assert spec['n']==24
    s=inspect.getsource(fold).replace('recheck/opport/','recheck/proposal/').replace("ticket('opport'","ticket('proposal'")
    s=s.replace('for s in (0,1):','for s in (0,1,2):').replace('a,b=pay[s::2],pay[1-s::2]','''a=pay[s::3];b=[v for k,v in enumerate(pay)if k%3!=s]''')
    s=s.replace('mean(dif[1-s::2])','mean(v for k,v in enumerate(dif)if k%3!=s)').replace('sum(win[1-s::2])','(sum(v for k,v in enumerate(win)if k%3!=s)/2)')
    body=inspect.getsource(go).replace('opport','proposal')
    # Odd number of cases. The two workers may have completed a different
    # number of even and odd columns at an intermediate observation.
    first=body.index('    limit=min(');last=body.index('    assert limit',first)
    body=body[:first]+'''    limit=next((k for k in range(spec['n']) if any(not (OUT/f"recheck/proposal/{g['name']}-{k}.gz").is_file() for g in spec['cases'])),spec['n'])
    limit-=limit%3
'''+body[last:]
    for x in ['OFFERS','GATE','COMMON']:body=body.replace(x+'.csv','POST-'+x+'.csv')
    env=dict(globals(),styles=methods)
    exec(s+'\n'+body,env)
    env['go']()
if __name__=='__main__':
    if sys.argv[1]=='register':register()
    else:aggregate()
