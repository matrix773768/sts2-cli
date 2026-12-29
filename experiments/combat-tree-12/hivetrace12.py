"""Inspect the first rejected edge by replaying a saved development tape."""
from hive12 import *
def debug(tag,label,scan):
    prepare(tag)
    with closing(observe(Compact()))as lab:
        for r in get('hive/'+scan+'.json')['records']:
            c,j=r['cell'],r['j']
            key=f'hive/{label}/{c}-{j}.gz'
            if not (OUT/key).is_file():continue
            z=get(key)
            if not z.get('failed'):continue
            t=z['math'];k=len(t['paid'])
            if k>=len(t['codes']):continue
            req,_=oldmath.sample('dev',*r['pair'])
            f,=lab.p(**req,init=True,history=True)
            bars,g=opening(f,lab.u);assert not bars
            s=g.init
            for idx,act in zip(t['tape'][:k],t['codes'][:k],strict=True):
                nf,=lab.p(actions=[idx])
                s,_,_,_=lab.advance(g,s,act,lab.u,f['board']['hp'],nf,[0]*3)
                f=nf
            y,=lab.p(actions=[t['tape'][k]])
            cost,_,_,d,v=lab.u.step(g,s,t['codes'][k])
            view=y.get('board',{})
            info(c,j,'step',k+1,g.label(t['codes'][k]),'cost',cost,'rows',len(v),'real',y.get('paid'),
                 view.get('energy'),view.get('enemies'))
            causes=Counter()
            for wt,a in v:
                try:w.project8(g,a,view)
                except Exception as ex:causes[signature(ex)]+=1
            info('predicted',[(n,e)for n,e in enumerate(v[0][1][3:])if e],causes.most_common(6))
if __name__=='__main__':debug(*sys.argv[1:])
