"""Feasibility only. Restricted menus cannot certify full-action minima."""
from subset5 import *
def try_layer(task,depth,home,limit=180000000):
    k=task['k']
    f=real(k);assert sha(raw(f))==task['start']
    g=Quotient(f,task['action_set'])
    assert g.code==task['code']
    p=home/str(depth)
    if (p/'checked.json').exists():return read(p/'checked.json')
    w=width5(g,depth,0)
    if not w:return dict(status='width')
    p.mkdir(parents=True,exist_ok=True)
    cap={8:2250000,16:1810000,32:1350000}[w]
    name='sub'+str(w)
    if not (p/'answer.json').exists():
        fname='path.txt'
        if (p/fname).exists():fname='resume'+str(time.time_ns())+'.txt'
        m=Machine(name,p)
        a=stamp(m);x=m.solve(g,g.init,depth,0,limit,cap,0,fname);b=stamp(m);m.close()
        store(p/'answer.json',dict(k=k,task=task,depth=depth,name=name,limit=limit,cap=cap,result=x,meta=m.meta['src'],
              cpu=b[1]-a[1],wall=b[0]-a[0],peak=b[2],file=fname,free=safe(),ram=ram(),at=now()))
    v=read(p/'answer.json');x=v['result']
    v['status']=x.get('stop','open')
    if 'lo'in x and x['up']!='inf':
        m=Machine(name,p)
        check=audit(m,g,g.init,depth,0,2100000,v['file'])
        m.close()
        v.update(check=check,witness=hashfile(p/v['file']))
        if 'value'in check:
            assert check['value']==x['up']and check['states']==x['proof']
            v['status']='complete'
        else:v['status']='reader-cap'
    v['at2']=now()
    store(p/'checked.json',v)
    print(k,task['level'],depth,v['status'],round(v['wall']/1e9,2),x.get('ub'),now(),flush=True)
    return v
def queue(tag,worker,workers,sec):
    p=J/f'subsets/{tag}'
    tasks=read(p/'plan.json')['jobs']
    until=time.monotonic()+sec
    for i,task in enumerate(tasks):
        if i%workers!=worker:continue
        home=p/str(task['k'])/str(task['level'])
        if (home/'end.json').exists():continue
        depths=[5,8,10,12,15,18,22];low=1;record=[]
        while depths:
            while ram()[1]<7e9 and left()>4800 and time.monotonic()<until:time.sleep(30)
            if left()<4800 or time.monotonic()>=until:return
            safe(10e9);t=depths.pop(0)
            result=try_layer(task,t,home);status=result['status']
            record.append([t,status])
            if status=='complete':break
            if status=='open':low=t
            elif t-low>1:depths=[(t+low)//2]
            else:break
        store(home/'end.json',dict(sequence=record,at=now()))
if __name__=='__main__':queue(sys.argv[1],*map(int,sys.argv[2:]))
