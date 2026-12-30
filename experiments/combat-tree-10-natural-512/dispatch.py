"""Offset process launch times. No changes inside any frozen worker or controller."""
from playrun import *
def launch(p,t):
    verify()
    assert p>=1 and t>=1 and p+t<=8
    total=get('freeze.json')['n']
    token=locked()
    todo={}
    for a,n in [('T',t),('P',p)]:
        indices=[]
        for i in range(total):
            key=slot('paired',a,i)
            if (OUT/key).is_file():
                assert (OUT/f'issued/paired/{a}/{i:04}.json').is_file()
                continue
            assert not (OUT/f'issued/paired/{a}/{i:04}.json').exists(),(a,i)
            indices.append(i)
        todo[a]=[batch for j in range(n)if (batch:=indices[len(indices)*j//n:len(indices)*(j+1)//n])]
    info('outstanding',token,{m:list(map(len,x))for m,x in todo.items()})
    pool=[]
    for j in range(max(t,p)):
        for a in 'TP':
            if j>=len(todo[a]):continue
            arr=todo[a][j];start=arr[0];end=arr[-1]+1
            if pool:time.sleep(3.65)
            log=OUT/'runlogs'/f'{time.time_ns()}-{a}-{j}.log'
            with log.open('xb')as f:
                cmd=[sys.executable,'-B','-X','utf8','-u',str(HOME/'playrun.py'),'worker','paired',a,str(start),str(end),'1']
                pool.append((subprocess.Popen(cmd,stdout=f,stderr=-2),log))
    errors=[k.name for proc,k in pool if proc.wait()!=0]
    assert not errors,errors
    assert all((OUT/slot('paired',a,i)).is_file()for i in range(total)for a in 'PT')
if __name__=='__main__':launch(*map(int,sys.argv[1:]))
