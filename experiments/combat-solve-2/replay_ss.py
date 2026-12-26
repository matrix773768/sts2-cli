"""Read-only single-case reproduction. No writes to an existing run."""
from runss import *
import io
def replay(name):
    from read_ss import locked,actual,Host,Dual,Unit,audit,read,Zss
    rows=locked()
    i=int(name[1:])-1
    assert 0<=i<len(rows)and name==f'T{i+1:02d}'
    r=rows[i];x=actual([r])[r['entry']]
    lab=Host();u=Dual('final');w=Unit('w')
    try:
        v=audit(r,x,lab,u,w)
        assert v==read(Zss/f"cold/{r['rank']}.gz")
        print(name,r['room'],r['enc'],r['added'],v['refs']['D']['loss'],len(v['events']),len(v['sides']),'verified')
    finally:lab.close();u.close();w.close()
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='worker':
        assert sys.stdin.buffer.readline()==b'GO\n';replay(sys.argv[2])
    else:
        watch=Watch([home,root],budget,io.StringIO())
        watch.check('start');job=Tree()
        try:
            p=subprocess.Popen([sys.executable,'-B','-X','utf8',__file__,'worker',sys.argv[1]],stdin=-1)
            job.gated(p);watch.check('dispatch',job,p);p.stdin.write(b'GO\n');p.stdin.close()
            while True:
                try:p.wait(timeout=.9);break
                except subprocess.TimeoutExpired:watch.check('tick',job)
            watch.check('end',job);assert p.returncode==0
        finally:job.close()
