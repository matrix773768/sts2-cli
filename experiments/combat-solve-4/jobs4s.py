from scope4s import *
def schedule():
    prev=auth4()
    v=read(Z4s/'plan.json')
    assert v['code']==hashfile(H4s/'scope4s.py') and v['cases']==hashfile(Z4s/'selected.gz')
    rows=read(Z4s/'selected.gz')
    assert choose(read(Z4s/'scope-candidate.gz'))==rows
    return rows
class Logged(Engine):
    def __init__(self,tag):
        super().__init__(tag);self.events=[]
    def plan(self,g,s,mode,width=4,picks=3):
        q,m=super().plan(g,s,mode,width,picks)
        events=list(map(int,self.call(g,'meters',s)))
        assert len(events)==10
        self.events.append(events)
        return q,m
def session(lab,r,x,mode,tag):
    u=Logged(tag)
    try:
        assert assess(u,r,x['f'])[0]==r['stage']
        rec=record(lab,u,r,x,mode)
        rec['events']=u.events
    finally:
        if u.p.poll()is None:u.close()
    return rec
def develop():
    sub=[r for r in schedule()if r['part']=='build'and r['stage']!='base']
    lab=Host();data=actual(sub)
    try:
        for r in sub:
            k=r['rank'];p=f'dev/{k}.gz'
            if (Z4s/p).exists():continue
            z=session(lab,r,data[r['entry']],2,'candidate')
            put4s(p,z);show(z)
    finally:lab.close()
if __name__=='__main__':develop()
