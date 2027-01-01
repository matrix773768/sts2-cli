from lab11 import *
from contextlib import ExitStack
def rings(group,prefix,direction):
    guard()
    with ExitStack() as ctx:
        jobs=[]
        for i in range(2):
            label=prefix+str(i)
            out=ctx.enter_context((H/'logs'/(label+'.log')).open('xb'))
            ps=subprocess.Popen([sys.executable,'-B','-u','arena11.py',label,group+str(i),direction],cwd=E,stdout=out,stderr=-2)
            jobs.append(ps)
            print(label,ps.pid,flush=True)
        codes=[p.wait() for p in jobs]
        assert not any(codes),codes
if __name__=='__main__':
    for g,n,r in [('hard','forward','0'),('hard','backward','1'),('short','brief','0'),('short','check','1')]:
        rings(g,n,r)
