"""Targeted deepening of remaining strict and actual-difference examples. Historical development only."""
from policy6 import *
def focus():
    lock();rows=get('pool.gz')
    cases=tab('COMPLETE.csv')
    jobs=[]
    for z in cases:
        if z['saved']or z['source']=='estimate'and int(z['observed'])==0:continue
        for k,field in enumerate(['base','controller']):
            if not z[field]:jobs.append((int(z['pos']),z['arm'],int(z['step']),k))
    assert len(set(jobs))==len(jobs)
    (OUT/'large').mkdir(exist_ok=True)
    def read(pos,name,at,i):
        return f'large/{pos}-{name}-{at}-{i}.gz'
    def task(args):
        pos,name,at,i=args
        dest=read(*args)
        if (OUT/dest).is_file():return
        with serve(TAG)as p,ref()as alt:
            r=rows[pos//4];u=get(f'price/{pos}-{name}-{at}.gz');q=get(f'math/{pos}.gz')
            j=next(z for z in q['games'][name]['J']if z[0]==at)
            result=priceonline(p,alt,r,name,at,u['x'],not i,j,u['z'][i]['route'],36000 if j[4]==1 else 14400)
            if result['value']:assert F(result['value'])>=F(u['z'][i]['l'])
            print(pos,i,result['value'],result['stop'],len(result['memo']));save(dest,result)
    with ThreadPoolExecutor(4)as pool:list(pool.map(task,jobs))
    out=[];hot=[]
    for z in cases:
        pos,name,at=int(z['pos']),z['arm'],int(z['step']);n=f'{pos}-{name}-{at}.gz'
        if not any(t[:3]==(pos,name,at) for t in jobs):out.append(z);continue
        a=get(z['folder']+'/'+n)
        for i in (0,1):
            if (pos,name,at,i)in jobs:a['v'][i]=get(read(pos,name,at,i))
        b,c=a['v'];v,w=b['value'],c['value']
        z.update(folder='focused',base=v,controller=w,saved=str(F(v)-F(w))if v and w else '',n0=len(b['memo']),n1=len(c['memo']))
        save('focused/'+n,dict(summary=z,v=a['v']))
        out.append(z);hot.append(z)
    table('FOCUS.csv',hot);table('CONDITIONAL.csv',out)
if __name__=='__main__':focus()
