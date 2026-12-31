"""Every prediction-only deletion that changed the opening on the dev panel."""
from force4 import *
def task():
    roster=[]
    for j in range(len(dev())):
        x=get(W/f'field/F-{j}.gz')['result']['log'][0]
        y=get(W/f'deletion/{j}.gz')['result']['log'][0]
        assert x['work']==y['work']and x['state']==y['state']
        if x['a']!=y['a']:
            roster.append(dict(j=j,z=0,key=f'fade{j}',count=16,reference='fade',arms=[[x['a']],[y['a']]]))
    return roster
if __name__=='__main__':
    if sys.argv[1]=='lock':
        lock('EFFECT',dict(tasks=task(),population='all dev opening reversals after deleting newly inflicted second hand Vulnerable on the prediction side. Both arms rejoin the same unchanged continuation. Diagnostic only.',T=fac.live_bin('confirm1')),[D/'CHECKS.json'])
    else:
        def load(path):
            if path==D/'CHECKS.json':return get(D/'EFFECT.json')
            return get(path)
        bind(runset,get=load)(0,1)
