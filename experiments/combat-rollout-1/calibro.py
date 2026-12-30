"""Use measured cost *only* on development. All quotas independent of room ID."""
from trialsro import *
from tablesro import timing,groups
from statistics import mean
def knotted(name,curve,labels):
    anchors={m:mean(z['ms'] for z in t) for (m,),t in groups(timing(curve),['method'])}
    print(anchors)
    def fit(names,levels):
        low,mid,high=[anchors[t] for t in names]
        slope=(high-low)/(levels[-1]-levels[0])
        assert slope>0
        base=anchors['rank0']
        return min(levels[-1]*2,max(2,round(levels[1]+(base-mid)/slope)))
    b=fit(('bLow','bMid','bHigh'),(16,32,64))
    t=fit(('cLow','cMid','cHigh'),(8,16,32))
    methods=arms(t,t);methods['B0']=cfg(1,b,round(b*1.5))
    if 'net'in labels:
        w=max(2,round(8*(anchors['rank0']-30)/(anchors['net']-30)))
        methods['G']=cfg(1,w,round(w*1.5),2)
    info(methods,save('calib/'+name+'.json',dict(at=now(),source=curve,clock=anchors,methods=methods)))
def adjust(name,curve,keep):
    anchors={m:mean(z['ms'] for z in t) for (m,),t in groups(timing(curve),['method'])}
    x=read(next((OUT/'path'/curve).glob('*.gz')))['methods']
    for k in list(x):
        if k not in keep.split(','):
            del x[k];continue
        if not x[k].get('mode'):continue
        base=anchors['rank0']
        actual=mean([anchors['target'],anchors['order']]) if k in ['target','order']else anchors[k]
        ratio=max(.45,min(2.,(base-30)/max(actual-30,1)))
        for v in ['n','k']:x[k][v]=max(2,round(x[k][v]*ratio))
    assert x['order']['n']==x['target']['n'] and x['order']['k']==x['target']['k']
    info(x,save('calib/'+name+'.json',dict(at=now(),source=curve,clock=anchors,methods=x)))
def broad():
    anchors={m:mean(z['ms']for z in t)for (m,),t in groups(timing('widepilot'),['method'])}
    plan=get('calib/candidate.json')
    q=(anchors['rank0']-30)/(anchors['G8']-30)
    plan['methods']['G8']=cfg(1,max(2,round(7*q)),max(2,round(9*q)),2)
    plan.update(at=now(),wideclock=anchors,parent=digest(OUT/'calib/candidate.json'))
    info(anchors,plan['methods'],save('calib/final.json',plan))
if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    dict(fit=knotted,match=adjust,broad=broad)[cmd](*args)
