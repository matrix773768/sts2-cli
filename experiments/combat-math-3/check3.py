from freeze3 import *
def execute():
    z=unlock3();plan=list(math3.read(Z3/'plan.csv'));assert plan==plan3(z['aliases']['seeds'])
    p=Probe('g3');x=X('x2');c=Solver(*z['tags']);q=pair.Candidate('q1')
    spent=Counter();stopped=False;refs={}
    try:
        for j,r in enumerate(plan):
            name=f'check/{j:02}.gz';a=r['arm'];k=r['deck']
            inp=req(int(r['master']),int(r['enc']),1 if k=='R'else 3)
            if not (Z3/name).exists():
                gate()
                if stopped:v=dict(error='10x stop')
                elif a=='X':v=play(p,x,inp,z['X'])
                elif a=='G6':
                    assert z['G6'][r['enc']]==battles.recipe('G6',int(r['enc']),4)
                    v=battles.play2(p,q,inp,'g6',z['Cplus'])
                else:v=battles.play2(p,c,inp,'plus',z['Cplus'])
                put3(name,dict(r=r,inp=inp,record=v))
            item=read(Z3/name);v=item['record'];assert item['r']==r and item['inp']==inp
            refs[name]=hashfile(Z3/name)
            if 'error'in v:print(j,v['error'][-500:])
            else:spent[k,a]+=v['cpu']
            if j%5==4:
                if j>=19 and any(spent[d,'X']>=10*max(1,spent[d,base])for d,base in [('R','G6'),('RB','Cplus')]):stopped=True
                print(j+1,now(),stopped)
        put3('done.json',dict(refs=refs,stop=stopped,at=now(),lock=hashfile(Z3/'freeze.json')))
    finally:p.close();x.close();c.close();q.close()
if __name__=='__main__':execute()
