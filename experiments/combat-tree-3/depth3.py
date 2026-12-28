"""Two-frontier diagnostic in tune only. Restrict to complete, deterministic first C."""
from planner3 import *
class Split:
    def __init__(self,c):self.c=c
    def send(self,rows):
        all0=[];used=0
        for i in range(0,len(rows),256):
            z=self.c.send(rows[i:i+256])
            all0.extend(z['leaves']);used+=z['elapsed_internal_ns']
        return dict(leaves=all0,elapsed_internal_ns=used)
class Through:
    def __init__(self,h):self.h=h;self.after=set();self.count=0;self.skip=False
    def __call__(self,**q):
        after=q.get('fork')in self.after or self.skip
        v=self.h(**q,skip=self.skip)
        if q.get('fork')=='begin':return v
        if self.skip:
            if not v.get('crossed'):raise Block('did-not-hit-first')
            self.count+=1
        if 'cursor'in v and after:self.after.add(v['cursor'])
        if 'marker'in v:assert after
        return v
class Deep(Planner):
    def edge(self,state,a):
        # Both DEV finalists have one nonrandom, nonterminal first-turn path.
        self.h.skip=a==0 and state.cur not in self.h.after
        try:return super().edge(state,a)
        finally:self.h.skip=False
    def getmenu(self,state,root):
        z=super().getmenu(state,root)
        if not root:return z
        assert z==self.base['menu']
        v=[z[j]for j in self.index]
        assert all(a['path'][-1]==0 and not a['win']for a in v)
        return v
def run(name,tag,inputs,n):
    import backup3
    with batch(tag)as svc:
        h,u,p,c=svc
        for i in map(int,inputs.split(',')):
            r=get('tune.gz')['rows'][i];base0=get(f'devbook1/{i}.gz')
            assert base0['A']['complete'] and base0['B']['complete']
            b=base0['B'];f,g=h.start(r)
            wrapper=Through(h)
            x=Deep((wrapper,u,p,Split(c)),g,r['room'],int(n))
            x.base=b;x.index=b['order'][0][:2]
            start=tick()
            q=x.run(f,g.init)
            print(i,'cross',wrapper.count,x.index,q.get('ix'),q.get('reason'),str(q.get('detail',''))[-400:],q['count'],round(q['ns']/1e6))
            v=None
            if q['complete']:
                v=backup3.solve(x.tree,'B')
                assert int(v['action'])==q['ix'][0]
            save(f'{name}/{i}.gz',dict(check=v,first=x.index,cross=wrapper.count,second=q,tree=x.tree,boards=x.cards if v else []))
if __name__=='__main__':run(*sys.argv[1:])
